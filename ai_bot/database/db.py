"""SQLite database for users, conversations, and usage tracking."""

import json
import os
from datetime import date, datetime

import aiosqlite


class Database:
    def __init__(self, path: str) -> None:
        self._path = path
        self._db: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        os.makedirs(os.path.dirname(self._path) or ".", exist_ok=True)
        self._db = await aiosqlite.connect(self._path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._create_tables()

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    async def _create_tables(self) -> None:
        assert self._db
        await self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                username    TEXT DEFAULT '',
                first_name  TEXT DEFAULT '',
                is_admin    INTEGER DEFAULT 0,
                daily_limit INTEGER DEFAULT 0,
                created_at  TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS conversations (
                user_id    INTEGER PRIMARY KEY,
                role_name  TEXT DEFAULT 'assistant',
                messages   TEXT DEFAULT '[]',
                updated_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS usage (
                user_id INTEGER,
                date    TEXT,
                count   INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, date)
            );
            """
        )
        await self._db.commit()

    # ── users ──

    async def get_or_create_user(
        self,
        user_id: int,
        username: str = "",
        first_name: str = "",
        default_limit: int = 50,
    ) -> dict:
        assert self._db
        row = await self._db.execute_fetchall(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        if row:
            await self._db.execute(
                "UPDATE users SET username = ?, first_name = ? WHERE user_id = ?",
                (username, first_name, user_id),
            )
            await self._db.commit()
            return dict(row[0])

        await self._db.execute(
            "INSERT INTO users (user_id, username, first_name, daily_limit) VALUES (?, ?, ?, ?)",
            (user_id, username, first_name, default_limit),
        )
        await self._db.commit()
        r = await self._db.execute_fetchall(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        return dict(r[0])

    async def set_admin(self, user_id: int, is_admin: bool) -> None:
        assert self._db
        await self._db.execute(
            "UPDATE users SET is_admin = ? WHERE user_id = ?",
            (1 if is_admin else 0, user_id),
        )
        await self._db.commit()

    async def set_user_limit(self, user_id: int, limit: int) -> None:
        assert self._db
        await self._db.execute(
            "UPDATE users SET daily_limit = ? WHERE user_id = ?", (limit, user_id)
        )
        await self._db.commit()

    async def get_all_users(self) -> list[dict]:
        assert self._db
        rows = await self._db.execute_fetchall(
            "SELECT * FROM users ORDER BY created_at DESC"
        )
        return [dict(r) for r in rows]

    # ── usage ──

    async def get_today_usage(self, user_id: int) -> int:
        assert self._db
        today = date.today().isoformat()
        rows = await self._db.execute_fetchall(
            "SELECT count FROM usage WHERE user_id = ? AND date = ?",
            (user_id, today),
        )
        if rows:
            return int(rows[0]["count"])
        return 0

    async def increment_usage(self, user_id: int) -> int:
        assert self._db
        today = date.today().isoformat()
        await self._db.execute(
            """
            INSERT INTO usage (user_id, date, count) VALUES (?, ?, 1)
            ON CONFLICT(user_id, date) DO UPDATE SET count = count + 1
            """,
            (user_id, today),
        )
        await self._db.commit()
        return await self.get_today_usage(user_id)

    async def get_total_usage(self, user_id: int) -> int:
        assert self._db
        rows = await self._db.execute_fetchall(
            "SELECT COALESCE(SUM(count), 0) AS total FROM usage WHERE user_id = ?",
            (user_id,),
        )
        return int(rows[0]["total"])

    # ── conversations ──

    async def get_conversation(self, user_id: int) -> list[dict]:
        assert self._db
        rows = await self._db.execute_fetchall(
            "SELECT messages FROM conversations WHERE user_id = ?", (user_id,)
        )
        if rows:
            return json.loads(rows[0]["messages"])
        return []

    async def save_conversation(self, user_id: int, messages: list[dict]) -> None:
        assert self._db
        now = datetime.now().isoformat()
        await self._db.execute(
            """
            INSERT INTO conversations (user_id, messages, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET messages = excluded.messages, updated_at = excluded.updated_at
            """,
            (user_id, json.dumps(messages, ensure_ascii=False), now),
        )
        await self._db.commit()

    async def get_role(self, user_id: int) -> str:
        assert self._db
        rows = await self._db.execute_fetchall(
            "SELECT role_name FROM conversations WHERE user_id = ?", (user_id,)
        )
        if rows:
            return str(rows[0]["role_name"])
        return "assistant"

    async def set_role(self, user_id: int, role_name: str) -> None:
        assert self._db
        now = datetime.now().isoformat()
        await self._db.execute(
            """
            INSERT INTO conversations (user_id, role_name, messages, updated_at)
            VALUES (?, ?, '[]', ?)
            ON CONFLICT(user_id)
            DO UPDATE SET role_name = excluded.role_name,
                          messages = '[]',
                          updated_at = excluded.updated_at
            """,
            (user_id, role_name, now),
        )
        await self._db.commit()

    async def clear_conversation(self, user_id: int) -> None:
        assert self._db
        now = datetime.now().isoformat()
        await self._db.execute(
            """
            INSERT INTO conversations (user_id, messages, updated_at)
            VALUES (?, '[]', ?)
            ON CONFLICT(user_id)
            DO UPDATE SET messages = '[]', updated_at = excluded.updated_at
            """,
            (user_id, now),
        )
        await self._db.commit()

    # ── stats ──

    async def get_stats(self) -> dict:
        assert self._db
        today = date.today().isoformat()
        user_count = await self._db.execute_fetchall(
            "SELECT COUNT(*) AS c FROM users"
        )
        today_messages = await self._db.execute_fetchall(
            "SELECT COALESCE(SUM(count), 0) AS c FROM usage WHERE date = ?",
            (today,),
        )
        total_messages = await self._db.execute_fetchall(
            "SELECT COALESCE(SUM(count), 0) AS c FROM usage"
        )
        return {
            "users": int(user_count[0]["c"]),
            "today_messages": int(today_messages[0]["c"]),
            "total_messages": int(total_messages[0]["c"]),
        }
