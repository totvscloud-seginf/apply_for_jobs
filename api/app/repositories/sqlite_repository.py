from __future__ import annotations

import sqlite3

from app.config import settings
from app.repositories.base import SecretRecord, SecretRepository


class SQLiteSecretRepository(SecretRepository):
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(settings.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS secrets (
                    token TEXT PRIMARY KEY,
                    cipher_text TEXT NOT NULL,
                    max_views INTEGER NOT NULL,
                    views_used INTEGER NOT NULL,
                    ttl_days INTEGER NOT NULL DEFAULT 0,
                    ttl_extra_hours INTEGER NOT NULL DEFAULT 0,
                    expires_at_epoch INTEGER NOT NULL,
                    created_at_epoch INTEGER NOT NULL
                )
                """
            )
            existing_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(secrets)").fetchall()
            }
            if "ttl_days" not in existing_columns:
                conn.execute("ALTER TABLE secrets ADD COLUMN ttl_days INTEGER NOT NULL DEFAULT 0")
            if "ttl_extra_hours" not in existing_columns:
                conn.execute("ALTER TABLE secrets ADD COLUMN ttl_extra_hours INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        finally:
            conn.close()

    def cleanup_expired(self, now: int) -> int:
        conn = self._connect()
        try:
            cursor = conn.execute("DELETE FROM secrets WHERE expires_at_epoch <= ?", (now,))
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()

    def create_secret(
        self,
        token: str,
        cipher_text: str,
        max_views: int,
        ttl_seconds: int,
        ttl_days: int,
        ttl_extra_hours: int,
        now: int,
    ) -> int:
        conn = self._connect()
        try:
            expires_at = now + ttl_seconds
            conn.execute(
                """
                INSERT INTO secrets (
                    token, cipher_text, max_views, views_used, ttl_days, ttl_extra_hours, expires_at_epoch, created_at_epoch
                )
                VALUES (?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (token, cipher_text, max_views, ttl_days, ttl_extra_hours, expires_at, now),
            )
            conn.commit()
            return expires_at
        finally:
            conn.close()

    def consume_secret(self, token: str, now: int) -> SecretRecord | None:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM secrets WHERE token = ?", (token,)).fetchone()

            if row is None:
                conn.commit()
                return None

            if row["expires_at_epoch"] <= now:
                conn.execute("DELETE FROM secrets WHERE token = ?", (token,))
                conn.commit()
                return None

            views_used = int(row["views_used"]) + 1
            max_views = int(row["max_views"])

            if views_used >= max_views:
                conn.execute("DELETE FROM secrets WHERE token = ?", (token,))
            else:
                conn.execute("UPDATE secrets SET views_used = ? WHERE token = ?", (views_used, token))

            conn.commit()
            return SecretRecord(
                token=row["token"],
                cipher_text=row["cipher_text"],
                max_views=max_views,
                views_used=views_used,
                expires_at_epoch=row["expires_at_epoch"],
            )
        finally:
            conn.close()

    def revoke_secret(self, token: str) -> bool:
        conn = self._connect()
        try:
            cursor = conn.execute("DELETE FROM secrets WHERE token = ?", (token,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
