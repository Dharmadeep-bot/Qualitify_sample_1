"""Provider event ids already handled, so a redelivered webhook is applied once."""

from __future__ import annotations

from shopapp.data.database import Database


def first_time(db: Database, event_id: str, now: int) -> bool:
    """True exactly once per event id."""
    with db.connect() as conn:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO webhook_events (event_id, received_at) VALUES (?, ?)", (event_id, now)
        )
        return cursor.rowcount == 1
