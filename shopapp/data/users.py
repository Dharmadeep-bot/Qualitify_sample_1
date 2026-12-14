"""Users."""

from __future__ import annotations

import sqlite3
from typing import Optional

from shopapp.data.database import Database


def by_email(db: Database, email: str) -> Optional[sqlite3.Row]:
    with db.connect() as conn:
        return conn.execute(
            "SELECT id, email, password_hash, role FROM users WHERE email = ?", (email,)
        ).fetchone()


def email_of(db: Database, user_id: int) -> Optional[str]:
    with db.connect() as conn:
        row = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
    return row["email"] if row else None


def add(db: Database, email: str, password_hash: bytes, role: str = "customer") -> int:
    with db.connect() as conn:
        cursor = conn.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", (email, password_hash, role)
        )
        return int(cursor.lastrowid)
