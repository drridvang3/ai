from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class MemoryStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "memory.sqlite3"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    meta_json TEXT NOT NULL DEFAULT '{}',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_turns_session_id ON turns(session_id, id DESC)"
            )

    def add(self, session_id: str, role: str, content: str, meta: dict | None = None) -> None:
        payload = json.dumps(meta or {}, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO turns (session_id, role, content, meta_json) VALUES (?, ?, ?, ?)",
                (session_id, role, content, payload),
            )

    def recent(self, session_id: str, limit: int = 12) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content, meta_json FROM turns WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        items = []
        for row in reversed(rows):
            items.append(
                {
                    "role": row["role"],
                    "content": row["content"],
                    "meta": json.loads(row["meta_json"]),
                }
            )
        return items

    def search(self, session_id: str, query: str, limit: int = 5) -> list[dict[str, str]]:
        query = query.strip().lower()
        if not query:
            return []
        tokens = [t for t in query.split() if len(t) > 2]
        if not tokens:
            return []
        rows = self.recent(session_id, limit=200)
        ranked: list[tuple[int, dict[str, str]]] = []
        for item in rows:
            text = item["content"].lower()
            score = sum(1 for token in tokens if token in text)
            if score:
                ranked.append((score, item))
        ranked.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in ranked[:limit]]
