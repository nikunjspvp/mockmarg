from pathlib import Path

path = Path("bot.py")
text = path.read_text()
text = text.replace("from contextlib import contextlib\n", "")
text = text.replace("score REAL NOT INVALID", "score REAL NOT NULL")
text = text.replace("quiz_id TEXT NOT NOT NULL", "quiz_id TEXT NOT NULL")
path.write_text(text)
