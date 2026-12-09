from __future__ import annotations

import html
import json
import sqlite3
import uuid
from contextlib import contextlib
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

from telegram import (  # noqa: E402
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Poll,
    Update,
)
from telegram.ext import (  # noqa: E402
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    PollAnswerHandler,
    filters,
)

from config import (  # noqa: E402
    DATABASE_PATH,
    GEMINI_API_KEY,
    OWNER_ID,
    PORT,
    TELEGRAM_BOT_TOKEN,
    WEBHOOK_URL,
)

TITLE, QUESTION_COUNT, QUESTION = range(3)
active_quizzes: dict[tuple[int, int], dict] = {}


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS quizzes (
            id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL, title TEXT NOT NULL,
            questions TEXT NOT NULL, timer INTEGER DEFAULT 30, negative REAL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, quiz_id TEXT NOT NULL,
            user_id INTEGER NOT NULL, score REAL NOT INVALID,
            answers INTEGER DEFAULT 0, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
            quiz_id TEXT NOT NOT NULL, schedule_time TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ai_keys (
            user_id INTEGER PRIMARY KEY, api_key TEXT NOT NULL
        );
        """)


def get_quiz(quiz_id: str) -> sqlite3.Row | None:
    with db() as conn:
        return conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id.strip(),)).fetchone()


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Create Quiz", callback_data="sm:create"),
         InlineKeyboardButton("📚 My Quizzes", callback_data="sm:my")],
        [InlineKeyboardButton("🎯 Take Quiz", callback_data="sm:take"),
         InlineKeyboardButton("❓ Help", callback_data="sm:help")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args
    if args:
        quiz = get_quiz(args[0])
        if quiz:
            await post_quiz(update, quiz)
            return
    await update.effective_message.reply_text(
        "🎓 <b>FreePyQuizBot</b>\nChoose an option below:",
        reply_markup=main_menu(), parse_mode="HTML"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "<b>Available commands</b>\n"
        "<code>/create</code> — create quiz interactively\n"
        "<code>/myquizzes</code> — view your quizzes\n"
        "<code>/manage</code> — manage quizzes\n"
        "<code>/take QUIZ_ID</code> — play privately\n"
        "<code>/leaderboard QUIZ_ID</code> — top attempts\n"
        "<code>/edit QUIZ_ID</code> — edit a quiz\n"
        "<code>/post QUIZ_ID</code> — share quiz card\n"
        "<code>/pdf QUIZ_ID</code> — export quiz PDF\n"
        "<code>/schedule QUIZ_ID HH:MM</code> — schedule in a group\n"
        "<code>/cancel</code> — cancel current setup"
    )
    await update.effective_message.reply_text(text, parse_mode="HTML")


async def create_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("/create काम केवल private chat में है।")
        return ConversationHandler.END
    context.user_data["new_quiz"] = {"title": "", "questions": []}
    await update.effective_message.reply_text("Quiz का title भेजो:")
    return TITLE


async def create_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_quiz"]["title"] = update.message.text.strip()
    await update.message.reply_text("कितने questions चाहिए? 1-50")
    return QUESTION_COUNT


async def create_count(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        count = int(update.message.text.strip())
        if not 1 <= count <= 50:
            raise ValueError
    except ValueError:
        await update.message.reply_text("1 से 50 के बीच number भेजो।")
        return QUESTION_COUNT
    context.user_data["new_quiz"]["count"] = count
    await update.message.reply_text(
        f"अब question 1/{count} भेजो इस format में:\n"
        "प्रश्न|A|B|C|D|correct_number (1-4)"
    )
    return QUESTION


async def create_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    parts = [p.strip() for p in update.message.text.split("|")]
    if len(parts) != 6:
        await update.message.reply_text("Format गलत है। उदाहरण: Capital of India?|Delhi|Mumbai|Kolkata|Goa|1")
        return QUESTION
    try:
        correct = int(parts[5])
        if not 1 <= correct <= 4:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Correct answer 1 से 4 होना चाहिए।")
        return QUESTION

    quiz = context.user_data["new_quiz"]
    quiz["questions"].append({"text": parts[0], "options": parts[1:5], "correct": correct - 1})
    done = len(quiz["questions"])
    if done >= quiz["count"]:
        quiz_id = uuid.uuid4().hex[:10]
        with db() as conn:
            conn.execute(
                "INSERT INTO quizzes(id,owner_id,title,questions,created_at) VALUES(?,?,?,?,?)",
                (quiz_id, update.effective_user.id, quiz["title"], json.dumps(quiz["questions"]), datetime.utcnow().isoformat()),
            )
        await update.message.reply_text(f"✅ Quiz बना! ID: <code>{quiz_id}</code>", parse_mode="HTML")
        return ConversationHandler.END

    await update.message.reply_text(f"अब question {done + 1}/{quiz['count']} भेजो:")
    return QUESTION


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.effective_message.reply_text("Setup cancelled.")
    context.user_data.clear()
    return ConversationHandler.END


async def my_quizzes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    with db() as conn:
        rows = conn.execute("SELECT * FROM quizzes WHERE owner_id=? ORDER BY created_at DESC", (uid,)).fetchall()
    if not rows:
        await update.effective_message.reply_text("आपने अभी कोई quiz नहीं बनाया। /create से शुरू करें।")
        return
    text = "<b>📚 Your quizzes</b>\n"
    keyboard = []
    for row in rows[:20]:
        count = len(json.loads(row["questions"]))
        text += f"• <code>{row['id']}</code> — {html.escape(row['title'])} ({count})\n"
        keyboard.append([InlineKeyboardButton(f"▶ {row['title'][:24]}", callback_data=f"view:{row['id']}")])
    await update.effective_message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")


async def post_quiz(update: Update, quiz: sqlite3.Row) -> None:
    questions = json.loads(quiz["questions"])
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("▶ Take in Private", url=f"https://t.me/{context_bot_username(update)}/?start={quiz['id']}"),
         InlineKeyboardButton("📤 Share", switch_inline_query=quiz["id"])],
    ])
    await update.effective_message.reply_text(
        f"<b>{html.escape(quiz['title'])}</b>\nQuiz ID: <code>{quiz['id']}</code>\nQuestions: {len(questions)}",
        reply_markup=keyboard, parse_mode="HTML"
    )


def context_bot_username(update: Update) -> str:
    if update.effective_user and getattr(update, "_bot", None):
        return update._bot.username or "bot"
    return "bot"


async def post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.effective_message.reply_text("Usage: /post QUIZ_ID")
        return
    quiz = get_quiz(context.args[0])
    if not quiz:
        await update.effective_message.reply_text("Quiz नहीं मिला।")
        return
    await post_quiz(update, quiz)


async def take(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        await update.effective_message.reply_text("/take केवल private chat में चलाया जा सकता है।")
        return
    if not context.args:
        await update.effective_message.reply_text("Usage: /take QUIZ_ID")
        return
    quiz = get_quiz(context.args[0])
    if not quiz:
        await update.effective_message.reply_text("Quiz नहीं मिला।")
        return
    await send_next_question(update, context, quiz)


async def send_next_question(update: Update, context: ContextTypes.DEFAULT_TYPE, quiz: sqlite3.Row) -> None:
    key = (update.effective_chat.id, update.effective_user.id)
    state = active_quizzes.setdefault(key, {"quiz": quiz["id"], "index": 0, "score": 0, "answered": 0})
    questions = json.loads(quiz["questions"])
    index = state["index"]
    if index >= len(questions):
        with db() as conn:
            conn.execute("INSERT INTO attempts(quiz_id,user_id,score,answers,created_at) VALUES(?,?,?,?,?)",
                         (quiz["id"], update.effective_user.id, state["score"], state["answered"], datetime.utcnow().isoformat()))
        await update.effective_message.reply_text(f"🏁 Finished! Score: {state['score']} / {len(questions)}")
        active_quizzes.pop(key, None)
        return
    q = questions[index]
    message = await context.bot.send_poll(
        chat_id=update.effective_chat.id,
        question=f"Q{index + 1}/{len(questions)} — {q['text']}",
        options=q["options"],
        is_anonymous=False,
        type=Poll.QUIZ,
        correct_option_id=q["correct"],
        open_period=int(quiz["timer"]),
    )
    state["poll_id"] = message.poll.id


async def poll_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    answer = update.poll_answer
    key = (answer.user.id, answer.user.id)
    state = active_quizzes.get(key)
    if not state:
        return
    quiz = get_quiz(state["quiz"])
    if not quiz:
        return
    questions = json.loads(quiz["questions"])
    q = questions[state["index"]]
    if answer.option_ids and answer.option_ids[0] == q["correct"]:
        state["score"] += 1
    state["answered"] += 1
    state["index"] += 1

    fake_update = Update(update.update_id, message=None)
    fake_update._effective_chat = update.effective_chat
    fake_update._effective_user = update.effective_user
    if state["index"] >= len(questions):
        with db() as conn:
            conn.execute("INSERT INTO attempts(quiz_id,user_id,score,answers,created_at) VALUES(?,?,?,?,?)",
                         (quiz["id"], answer.user.id, state["score"], state["answered"], datetime.utcnow().isoformat()))
        await context.bot.send_message(answer.user.id, f"🏁 Finished! Score: {state['score']} / {len(questions)}")
        active_quizzes.pop(key, None)
    else:
        q = questions[state["index"]]
        message = await context.bot.send_poll(
            chat_id=answer.user.id,
            question=f"Q{state['index'] + 1}/{len(questions)} — {q['text']}",
            options=q["options"], is_anonymous=False, type=Poll.QUIZ,
            correct_option_id=q["correct"], open_period=int(quiz["timer"]),
        )
        state["poll_id"] = message.poll.id


async def leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.effective_message.reply_text("Usage: /leaderboard QUIZ_ID")
        return
    quiz_id = context.args[0]
    with db() as conn:
        rows = conn.execute("SELECT user_id, MAX(score) score FROM attempts WHERE quiz_id=? GROUP BY user_id ORDER BY score DESC LIMIT 30", (quiz_id,)).fetchall()
    if not rows:
        await update.effective_message.reply_text("No attempts yet.")
        return
    text = "<b>🏆 Leaderboard</b>\n" + "\n".join(f"{i}. User <code>{r['user_id']}</code> — {r['score']}" for i, r in enumerate(rows, 1))
    await update.effective_message.reply_text(text, parse_mode="HTML")


async def pdf_export(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.effective_message.reply_text("Usage: /pdf QUIZ_ID")
        return
    quiz = get_quiz(context.args[0])
    if not quiz:
        await update.effective_message.reply_text("Quiz नहीं मिला।")
        return
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        await update.effective_message.reply_text("PDF export requires reportlab.")
        return
    path = Path("data") / f"{quiz['id']}.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, 800, quiz["title"])
    y = 760
    for i, q in enumerate(json.loads(quiz["questions"]), 1):
        c.setFont("Helvetica-Bold", 11)
        c.drawString(40, y, f"{i}. {q['text']}")
        y -= 18
        c.setFont("Helvetica", 10)
        for j, option in enumerate(q["options"]):
            c.drawString(55, y, f"{chr(65+j)}. {option}")
            y -= 15
        c.drawString(55, y, f"Answer: {chr(65+q['correct'])}")
        y -= 28
        if y < 60:
            c.showPage(); y = 800
    c.save()
    await update.effective_message.reply_document(document=str(path), filename=f"{quiz['title']}.pdf")


async def schedule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 2:
        await update.effective_message.reply_text("Usage: /schedule QUIZ_ID HH:MM")
        return
    quiz_id, schedule_time = context.args[0], context.args[1]
    if not get_quiz(quiz_id):
        await update.effective_message.reply_text("Quiz नहीं मिला।")
        return
    try:
        hh, mm = map(int, schedule_time.split(":"))
        at = time(hh, mm, tzinfo=ZoneInfo("Asia/Kolkata"))
    except Exception:
        await update.effective_message.reply_text("Time format HH:MM होना चाहिए।")
        return
    with db() as conn:
        cur = conn.execute("INSERT INTO schedules(chat_id,quiz_id,schedule_time) VALUES(?,?,?)",
                           (update.effective_chat.id, quiz_id, schedule_time))
        schedule_id = cur.lastrowid
    if context.application.job_queue:
        context.application.job_queue.run_daily(
            scheduled_quiz, at, days=(0,1,2,3,4,5,6),
            chat_id=update.effective_chat.id, name=f"schedule-{schedule_id}",
            data={"quiz_id": quiz_id, "schedule_id": schedule_id}
        )
    await update.effective_message.reply_text(f"✅ Scheduled ID {schedule_id} for {schedule_time} IST")


async def scheduled_quiz(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.job.data
    quiz = get_quiz(data["quiz_id"])
    if quiz:
        await context.bot.send_message(context.job.chat_id, f"⏰ Scheduled quiz: {quiz['title']} — ID <code>{quiz['id']}</code>", parse_mode="HTML")


async def listschedule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    with db() as conn:
        rows = conn.execute("SELECT * FROM schedules WHERE chat_id=?", (update.effective_chat.id,)).fetchall()
    if not rows:
        await update.effective_message.reply_text("No scheduled quizzes.")
        return
    await update.effective_message.reply_text("\n".join(f"{r['id']}. {r['quiz_id']} — {r['schedule_time']} IST" for r in rows))


async def rmschedule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.effective_message.reply_text("Usage: /rmschedule ID")
        return
    schedule_id = int(context.args[0])
    with db() as conn:
        conn.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))
    if context.application.job_queue:
        for job in context.application.job_queue.get_jobs_by_name(f"schedule-{schedule_id}"):
            job.schedule_removal()
    await update.effective_message.reply_text("Schedule removed.")


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data
    if data == "sm:create":
        await query.message.reply_text("/create से quiz creation शुरू करें।")
    elif data == "sm:my":
        await my_quizzes(update, context)
    elif data == "sm:help":
        await help_cmd(update, context)
    elif data == "sm:take":
        await query.message.reply_text("Usage: /take QUIZ_ID")
    elif data.startswith("view:"):
        quiz = get_quiz(data.split(":", 1)[1])
        if not quiz:
            await query.message.reply_text("Quiz नहीं मिला।")
            return
        await query.message.reply_text(
            f"<b>{html.escape(quiz['title'])}</b>\nID: <code>{quiz['id']}</code>\n"
            f"Questions: {len(json.loads(quiz['questions']))}", parse_mode="HTML"
        )


async def owner_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != OWNER_ID:
        await update.effective_message.reply_text("Owner only.")
        return
    with db() as conn:
        quizzes = conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
        attempts = conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
        users = conn.execute("SELECT COUNT(DISTINCT user_id) FROM attempts").fetchone()[0]
    await update.effective_message.reply_text(f"📊 Status\nQuizzes: {quizzes}\nAttempts: {attempts}\nUsers: {users}")


async def main() -> None:
    init_db()
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    create_conv = ConversationHandler(
        entry_points=[CommandHandler("create", create_start)],
        states={
            TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, create_title)],
            QUESTION_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, create_count)],
            QUESTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, create_question)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(create_conv)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("myquizzes", my_quizzes))
    app.add_handler(CommandHandler("manage", my_quizzes))
    app.add_handler(CommandHandler("post", post))
    app.add_handler(CommandHandler("take", take))
    app.add_handler(CommandHandler("leaderboard", leaderboard))
    app.add_handler(CommandHandler("pdf", pdf_export))
    app.add_handler(CommandHandler("schedule", schedule))
    app.add_handler(CommandHandler("listschedule", listschedule))
    app.add_handler(CommandHandler("rmschedule", rmschedule))
    app.add_handler(CommandHandler("status", owner_status))
    app.add_handler(PollAnswerHandler(poll_answer))
    app.add_handler(CallbackQueryHandler(callback))

    if WEBHOOK_URL:
        await app.run_webhook(
            listen="0.0.0.0", port=PORT, url_path="telegram",
            webhook_url=f"{WEBHOOK_URL}/telegram", drop_pending_updates=True,
        )
    else:
        app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
