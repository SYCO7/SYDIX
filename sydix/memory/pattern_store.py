import sqlite3
from pathlib import Path
from typing import Iterable


class PatternStore:
    def __init__(self, db_path: str = "sydix.db"):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._memory_connection = (
            sqlite3.connect(self.db_path, check_same_thread=False)
            if self.db_path == ":memory:" else None
        )
        if self._memory_connection:
            self._memory_connection.row_factory = sqlite3.Row
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        if self._memory_connection is not None:
            return self._memory_connection
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    answer TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def add(self, topic: str, reason: str, answer: str = "") -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO patterns(topic, reason, answer) VALUES (?, ?, ?)",
                (topic, reason, answer),
            )
            return int(cursor.lastrowid)

    def all(self, limit: int = 100) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, topic, reason, answer, created_at FROM patterns ORDER BY id DESC LIMIT ?",
                (max(0, limit),),
            ).fetchall()
            return [dict(row) for row in rows]

    def search(self, topic: str, limit: int = 10) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, topic, reason, answer, created_at
                FROM patterns
                WHERE topic LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (f"%{topic.strip()}%", max(0, limit)),
            ).fetchall()
            return [dict(row) for row in rows]

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM patterns")
