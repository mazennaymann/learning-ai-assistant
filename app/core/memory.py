import logging
import sqlite3
import threading
import time
from pathlib import Path
from typing import Callable

Summarizer = Callable[[str, list[dict]], str]
_LOGGER = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session, id);
CREATE TABLE IF NOT EXISTS summaries (
    session TEXT PRIMARY KEY,
    summary TEXT NOT NULL
);
"""


class ConversationMemory:
    def __init__(self, path: Path | str = ":memory:") -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._lock = threading.RLock()
        with self._lock:
            self._db.executescript(_SCHEMA)
            self._db.commit()

    def add(self, session: str, role: str, content: str) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO messages(session, role, content, created) VALUES (?, ?, ?, ?)",
                (session, role, content, time.time()),
            )
            self._db.commit()

    def history(self, session: str) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT role, content FROM messages WHERE session = ? ORDER BY id", (session,)
            ).fetchall()
        return [{"role": role, "content": content} for role, content in rows]

    def window(self, session: str, max_chars: int) -> list[dict]:
        selected: list[dict] = []
        total = 0
        for message in reversed(self.history(session)):
            total += len(message["content"])
            if selected and total > max_chars:
                break
            selected.append(message)
        selected.reverse()
        while selected and selected[0]["role"] != "user":
            selected.pop(0)
        return selected

    def total_chars(self, session: str) -> int:
        with self._lock:
            row = self._db.execute(
                "SELECT COALESCE(SUM(LENGTH(content)), 0) FROM messages WHERE session = ?", (session,)
            ).fetchone()
        return int(row[0])

    def summary(self, session: str) -> str:
        with self._lock:
            row = self._db.execute("SELECT summary FROM summaries WHERE session = ?", (session,)).fetchone()
        return row[0] if row else ""

    def set_summary(self, session: str, summary: str) -> None:
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO summaries(session, summary) VALUES (?, ?)", (session, summary))
            self._db.commit()

    def clear(self, session: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM messages WHERE session = ?", (session,))
            self._db.execute("DELETE FROM summaries WHERE session = ?", (session,))
            self._db.commit()

    def compact(self, session: str, keep_last: int, summarizer: Summarizer) -> bool:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, role, content FROM messages WHERE session = ? ORDER BY id", (session,)
            ).fetchall()
        old = rows[:-keep_last] if keep_last > 0 else rows
        if not old:
            return False
        old_messages = [{"role": role, "content": content} for _, role, content in old]
        try:
            summary = summarizer(self.summary(session), old_messages).strip()
        except Exception:
            _LOGGER.exception("Conversation summarization failed for session %r", session)
            return False
        if not summary:
            return False
        with self._lock:
            self._db.execute("DELETE FROM messages WHERE session = ? AND id <= ?", (session, old[-1][0]))
            self._db.commit()
        self.set_summary(session, summary)
        return True
