# FreePyQuizBot — Commands, Handlers & Interfaces

This document inventories all user commands, owner administration tools, callback queries, inline queries, and conversational wizards in FreePyQuizBot.

---

## 1. Telegram Command Catalog

Commands marked with **[Group Ephemeral]** are configured via [`cmddata.json`](file:///root/freepyquizbot/cmddata.json) to appear only to the calling user in group chats (using Telegram's ephemeral command scope `BotCommandScopeAllGroupChats`).

### 1.1 Quiz Creation & Management
| Command | Arguments | Scope / Perms | Description |
| :--- | :--- | :--- | :--- |
| `/create` | None | Private | Initiates interactive quiz creation wizard (`ongoing_sessions[(uid, "create")]`). |
| `/done` | None | Private | Completes question addition during `/create` or poll export. |
| `/no_images`| None | Private | Skips image attachment prompt during quiz creation. |
| `/cancel` | None | Any | Aborts every pending prompt for the caller (create/edit, PDF options, schedule, poll export, `/aiquiz`/`/aitxt` FSM flows, language choices). Running quizzes are not stopped. |
| `/myquizzes`| None | **[Group Ephemeral]** | Paginated list of quizzes created by the user with quick action buttons. Large lists get `⏮` / `« 10` / `➡️` / `10 »` / `⏭` page jumps. |
| `/manage` | None | **[Group Ephemeral]** | Management dashboard: inspect stats, export files, or delete owned quizzes. Uses the same fast page jumps as `/myquizzes`. |
| `/edit` | `[quiz_id]` | Any | Interactive wizard to modify quiz title, question timer, negative marks, sections, and questions. Without an ID it lists the caller's own quizzes (paginated, with fast page jumps); tap one or send a quiz ID. Explicit IDs remain openable by the owner/admin, but the picker never shows other users' quizzes. Quiz creators also get **🧠 Verify & Fix Questions (AI)**: pick a live `gemini_webapi` model, audit the whole quiz through shared cookies for **wrong answers and wrong option content only** (typos, wording, and explanations are ignored), then preview every finding in a rich message with an **Apply changes** button. Nothing is modified until Apply is pressed. Limited to **one audit per user per day** (premium and owner included); the slot is refunded if the audit fails. |
| `/post` | `<quiz_id>` | Any | Posts an interactive quiz card with Play Now, Play in Group, and Inline Share buttons. |
| `/set_promo`| `<text>` | Any | Sets a custom promotional message displayed periodically during group quizzes. |
| `/set_password`| `<pwd>` | Any | Sets password hash for the Flask web portal (`creators_collection`). |

### 1.2 Group Competitions & Live Controls
| Command | Arguments | Scope / Perms | Description |
| :--- | :--- | :--- | :--- |
| `/schedule` | `<quiz_id> [HH:MM]`| Admin / Group | Schedules a quiz to automatically launch in the group at a specific IST time. |
| `/listschedule`| None | Group | Lists all upcoming scheduled quizzes for the current group chat. |
| `/rmschedule` | `<id>` | Admin / Group | Cancels and removes a scheduled quiz. |
| `/pause` | None | Admin / Group | Pauses the active running group or private quiz. |
| `/resume` | None | Admin / Group | Resumes a paused quiz from its last question and timer state. |
| `/fast` | `[1-10]` (def 3) | Group | Reduces question timer by 1–10 seconds. Auto-deletes confirmation. |
| `/slow` | `[1-10]` (def 3) | Group | Increases question timer by 1–10 seconds. Auto-deletes confirmation. |
| `/midresult`| `on \| off` | Group | Toggles intermediate leaderboard summaries posted every 5 questions. |
| `/finish`, `/stop`, `/end`| None | Admin / Group | Force-stops the active quiz and immediately runs the archival/scoring pipeline. |
| `/stoppoll` | None | Group | Stops an ongoing automated poll sequence task. |

### 1.3 Private Play, AI & Study Tools
| Command | Arguments | Scope / Perms | Description |
| :--- | :--- | :--- | :--- |
| `/start` | `[args]` | Any | Bot home menu. Supports deep links: `/start <quiz_id>`, `/start wronggc_<token>`, `/start poll_<quiz_id>_<sec>`. |
| `/take` | `<quiz_id>` | Private | Starts a private quiz in direct messages. |
| `/help` | None | Any | Opens bilingual (English/Hindi) interactive help guide powered by [`userhelper.py`](file:///root/freepyquizbot/userhelper.py). |
| `/leaderboard`| `<quiz_id>`| Any | Displays all-time top-30 leaderboard for a quiz. |
| `/setaikey` | `<api_key>` | Private | Saves personal Google Gemini API key in MongoDB `user_gemini_keys`. |
| `/aiquiz` | `[topic]` | Any | FSM-driven AI quiz generator (`AIQuizForm`: topic, question count, difficulty). |
| `/aitxt` | `[topic]` | Any | FSM-driven AI text generator (`AITxtForm`: topic, count 1–150, extra instruction ≤100 chars). Reuses `/aiquiz`'s 50-question chunked Gemini pipeline but sends only a `.txt` document in `cloner.py`'s protected layout with answer key. `/aitxt` uses a varied exam-question mix (direct, statement, true/false, assertion-reason, matching `A.`↔`I.` layout, codes, odd-one-out, ordering, fill-in-the-blank, NOT/EXCEPT, passage-based) where the topic allows; `/aiquiz` stays poll-compatible. Daily limit: 2 free / 15 premium. |
| `/endaiquiz`| None | Any | Cancels an ongoing `/aiquiz` generation setup. |
| `/modelpaper`| `<exam name>` | Any | Researches exam pattern via online search, writes multi-subject test paper PDF. (1/day). |
| `/solve` | `[reply/text]`| **[Group Ephemeral]** | Solves question via Gemini. Inline: `@freepyquizibot solve <question>`. |
| `/extq` | `[N]` (reply) | Any | Extracts questions from replied photo, PDF (up to 10 MB), or HTML file via Gemini OCR. |
| `/stickynotes`| `<topic>` | Any | Generates 6-panel revision sticky notes image with Kalam font and MathJax formulas. |
| `/hw` | `<topic>` | Any | Generates ruled notebook blue-ink study page in Kalam font. |
| `/book` | `<topic>` | Any | Generates multi-chapter paperback study book PDF with Wikimedia photos, tables, and index. |
| `/nlmmap` | `[--source url]`| Any | NotebookLM infographic from replied PDF or URL (calls `NOTEBOOKLM_API_URL`). |
| `/yt2notes` | `<youtube_url> [hindi\|english]` | Any | NotebookLM study-notes PDF from a YouTube video: two button steps (style, then size) feed `POST /v1/notes/youtube`; only the requester may tap. Free 2/day, Premium 15/day. |
| `/headlines`| None | Any | Daily bilingual India news digest PDF. |
| `/summary` | `<topic>` | Any | Concise revision summary bullet points. |
| `/search` | `<query>` | Any | Web search with Gemini grounding. |
| `/mistakes` | None | Private | Interactive mistakes revision quiz and 15-day rate-limited PDF export. |
| `/weakness` | None | Any | AI analysis of learning gaps and past quiz mistakes (tree-structured report). |
| `/poll` | None (reply) | Private | Converts forwarded Telegram polls into a structured `.txt` quiz file. |
| `/clone` | `<link>` | Private | Clones quizzes from `@QuizBot` or `@advance_quiz_bot` via Pyrogram userbot ([`cloner.py`](file:///root/freepyquizbot/cloner.py)). |

### 1.4 Exports & Media
| Command | Arguments | Scope / Perms | Description |
| :--- | :--- | :--- | :--- |
| `/pdf` | `<quiz_id>` | Any | Exports quiz as PDF (Book, Inline, or One-liner layouts) via [`pdfgen.py`](file:///root/freepyquizbot/pdfgen.py). |
| `/testseries`| `<quiz_id> [flags]`| Any | Authentic mock exam booklet with OMR sheet and solution blocks via [`testseries.py`](file:///root/freepyquizbot/testseries.py). |
| `/html` | `<quiz_id>` | Creator only | Standalone interactive offline HTML quiz with base64 images via [`format.html`](file:///root/freepyquizbot/format.html). |
| `/ppt` | `<quiz_id>` | Premium / Owner | Branded Aimers Qila PowerPoint deck (`.pptx`) via [`pptgen.py`](file:///root/freepyquizbot/pptgen.py). |
| `/video` | `<quiz_id>` | Premium / Owner | AI narrated video with Edge TTS, WeasyPrint, PyMuPDF, and FFmpeg. |

### 1.5 Owner & Administration Commands
| Command | Arguments | Scope / Perms | Description |
| :--- | :--- | :--- | :--- |
| `/top` | None | Owner only | Ranks top 10 creators by number of quizzes created (`creators_collection`). |
| `/best` | None | Owner only | Ranks top 25 most attempted quizzes across the platform. |
| `/status` | None | Owner only | Platform health: Turso document counts, RAM sessions, user totals, tracked group members. |
| `/ping` | None | Owner only | Live Render worker metrics: CPU/RAM bars with peaks, Telegram/Mongo latency, uptime. |
| `/backup` | None | Owner only | Generates complete ZIP backup of all Turso database collections. |
| `/restore` | None (reply zip)| Owner only | Restores Turso database collections from replied backup ZIP. |
| `/migrate` | None | Owner only | Safely migrates legacy MongoDB permanent collections to Turso. |
| `/addauth` | `<user_id>` | Owner only | Grants premium tier access (video/PPT exports and elevated limits). |
| `/rmauth` | `<user_id>` | Owner only | Revokes premium access. |
| `/ban` | `<uid> [reason]`| Owner only | Bans user; immediately updates in-memory `BanCheckMiddleware` cache. |
| `/unban` | `<uid>` | Owner only | Unbans user. |
| `/deleteall`| `<user_id>` | Owner only | Deletes all quizzes created by a specific user. |
| `/broadcast`| `<message>` | Owner only | Broadcasts message to all users registered in `users_collection`. |
| `/trash` | None | Owner only | Lists top 10 quizzes with highest question counts for cleanup review. |
| `/upload` | None (reply vid)| Owner only | Uploads replied quiz video directly to YouTube via Google API. |

---

## 2. CallbackQuery Dispatch Map

| Callback Prefix | Handler Function | Purpose |
| :--- | :--- | :--- |
| `sm:<action>` | `start_menu_callback` | Home menu navigation buttons. |
| `uh:<action>` | `user_help_callback` | Paginated command help navigation in [`userhelper.py`](file:///root/freepyquizbot/userhelper.py). |
| `gq_mode:<chat_id>:<quiz_id>:<mode>`| `group_mode_cb` | Selects "Start Quiz" (Normal) or "Custom Settings" in group. |
| `gq_cfg:<chat_id>:<quiz_id>:<step>:<val>`| `group_custom_config_cb` | Step-by-step group setup wizard (shuffle, time, marks, negative, exam). Exam mode sends questions as plain vote polls and reveals scores only at quiz end. |
| `wrong_review:<token>` | `wrong_answer_review_callback` | Renders personal wrong answer review table. |
| `pdf_lang:<hi\|en\|bilingual\|default>` | `create_pdf_language_callback` | Picks the language for the PDF waiting on its count in the `/create` questions step. |
| `editpick_page:<page>` | `edit_picker_page_cb` | Paginates the caller's own quiz picker shown by `/edit` without an ID. |
| `editpick:open:<quiz_id>` | `edit_picker_open_cb` | Opens the selected quiz in the edit wizard after creator/owner permission checks. |
| `edit_quiz:ai_fix:<quiz_id>` | `edit_cb` | Creator-only: loads the shared-cookie account's live Gemini models into inline buttons. |
| `edit_quiz:ai_run:<quiz_id>:<model_index>` | `edit_cb` | Creator-only: starts the whole-quiz audit with the selected `gemini_webapi` model. |
| `ai_fix:apply:<token>` / `ai_fix:cancel:<token>` | `ai_fix_callback` | Applies or discards the validated fixes from an AI verification preview (creator-only, 30-minute token). |
| `mistakes_menu:<action>` | `mistakes_menu_revise` / `export` / `weakness` | Menu selection for mistakes revision, PDF export, or AI weakness analysis. |
| `mistakes_revise:<count>` | `mistakes_revise_start` | Launches private practice quiz of N past mistakes. |
| `mistakes_export:<count>` | `mistakes_export_start` | Compiles and sends PDF of N past mistakes (15-day limit). |
| `solve:inline:<token>` | `inline_solve_callback` | Triggers Gemini solve for inline search result. |
| `mp_lang:<token>:<lang_idx>` | `modelpaper_language_cb` | Selects medium language for multi-language exam model papers. |
| `yt2notes_style:<token>:<style>` | `yt2notes_style_callback` | Picks the note style for a `/yt2notes` request (requester-only). |
| `yt2notes_size:<token>:<size>` | `yt2notes_size_callback` | Picks the page size and starts PDF generation (requester-only). |
| `yt2notes_cancel:<token>` | `yt2notes_cancel_callback` | Cancels a pending `/yt2notes` request (requester-only). |
| `myquizzes_page:<page>` | `page_cb` | Pagination controls for `/myquizzes`. |
| `manage_page:<page>` | `page_cb` | Pagination controls for `/manage`. |
| `viewquiz:<quiz_id>` | `view_quiz_cb` | Displays quiz metadata and question preview. |
| `statsquiz:<quiz_id>` | `stats_quiz_cb` | Displays quiz attempts and performance statistics. |
| `deletequiz:<quiz_id>` | `delete_quiz_cb` | Deletes a quiz owned by the calling user. |
| `exportquiz:<quiz_id>` | `export_quiz_cb` | Opens export options (PDF, HTML, TestSeries, PPT, Video). |
| `postcard:<quiz_id>` | `postcard_cb` | Sends interactive quiz card to the current chat. |
| `resume_quiz:<quiz_id>` | `resume_quiz_cb` | Resumes paused quiz from inline prompt. |
| `stop_quiz:<quiz_id>` | `stop_quiz_cb` | Aborts quiz from inline prompt. |
| `trash_del:<doc_id>` | `trash_del_cb` | Deletes quiz from `/trash` review menu. |
| `trash_refresh` | `trash_refresh_cb` | Refreshes `/trash` candidate list. |

---

## 3. Inline Queries (`@dp.inline_query`)

1. **Chess Matchmaker (`chess*`)**:
   - Matches: `F.query.lower().startswith("chess")`.
   - Generates game ID `chess_<uuid>`.
   - Returns Mini App join card: `https://t.me/<bot_username>/app?startapp=<game_id>`.
   - On selection (`@dp.chosen_inline_result`), notifies Koyeb chess backend at `/api/create_game`.
2. **Gemini Solver (`solve <question>`)**:
   - Matches query starting with `solve `.
   - Registers question token with 10-minute TTL (`INLINE_SOLVE_REQUEST_TTL_SECONDS`).
   - Returns result card with "✨ Solve with Gemini" button (`callback_data="solve:inline:<token>"`).
3. **Quiz Sharing (`<quiz_id>`)**:
   - Matches alphanumeric quiz IDs.
   - Returns formatted quiz article with "Play Now", "Play in Group", and "Share" action buttons.

---

## 4. Chat Member Tracking (`@dp.my_chat_member`)

Tracks changes to the bot's membership status in groups and supergroups:
- **Bot Added (`old_status in {"left", "kicked"}`)**:
  - Checks `bot_groups_collection.has_storage_key(event.chat.id)`. If newly added, sends real-time alert to `OWNER_ID`:
    - Group title, Chat ID, chat type.
    - Public `@username` or exported invite link.
    - User who added the bot (name + user ID).
    - Chat member count (`format_compact_count`).
  - Records chat metadata into Turso `bot_groups_collection`.
- **Bot Removed / Kicked (`status in {"left", "kicked"}`)**:
  - Removes record from Turso `bot_groups_collection`.
  - Calls `cleanup_group_quiz_sessions(event.chat.id)`: immediately deletes local session files (`<DATA_ROOT>/sessions/group_<chat_id>_*.json`), mirrors deletion to MongoDB `active_sessions`, and cancels active timer tasks in `running_group_tasks`. This prevents the watchdog from re-arming zombie quizzes for unreachable chats.

