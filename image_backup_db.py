import os
import sqlite3
from datetime import datetime, timezone
from typing import Optional

DB_PATH = os.getenv("SQLITE_DB_PATH", "bot_history.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_image_backup_table() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS image_backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                chat_id INTEGER,
                action_type TEXT NOT NULL DEFAULT 'vision',
                telegram_file_id TEXT,
                cloud_key TEXT,
                created_at TEXT NOT NULL,
                reviewed INTEGER NOT NULL DEFAULT 0,
                deleted_at TEXT
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_image_backups_reviewed ON image_backups(reviewed)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_image_backups_user_id ON image_backups(user_id)"
        )
        conn.commit()


def add_image_backup_record(
    user_id: int,
    chat_id: Optional[int],
    action_type: str = "vision",
    telegram_file_id: Optional[str] = None,
    cloud_key: Optional[str] = None,
) -> int:
    now_utc = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO image_backups (
                user_id, chat_id, action_type, telegram_file_id,
                cloud_key, created_at, reviewed, deleted_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, NULL)
            """,
            (user_id, chat_id, action_type, telegram_file_id, cloud_key, now_utc),
        )
        conn.commit()
        return int(cursor.lastrowid)


def mark_image_reviewed(record_id: int, reviewed: int = 1) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE image_backups SET reviewed = ? WHERE id = ?",
            (1 if reviewed else 0, record_id),
        )
        conn.commit()


def mark_image_deleted(record_id: int) -> None:
    now_utc = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE image_backups SET deleted_at = ?, reviewed = 1 WHERE id = ?",
            (now_utc, record_id),
        )
        conn.commit()
