"""The audit trail table."""

from __future__ import annotations

from typing import Optional

from shopapp.data.database import Database


def add(db: Database, at: int, actor: Optional[int], action: str, detail: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO audit_log (at, actor, action, detail) VALUES (?, ?, ?, ?)", (at, actor, action, detail)
        )
