"""Coupon codes and their use."""

from __future__ import annotations

import sqlite3

from shopapp.data.database import Database


class CouponRejected(Exception):
    """The coupon is unknown, expired or used up."""


def add(db: Database, code: str, percent: int, expires_at: int, max_uses: int) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO coupons (code, percent, expires_at, max_uses) VALUES (?, ?, ?, ?)",
            (code, percent, expires_at, max_uses),
        )


def redeem(conn: sqlite3.Connection, code: str, now: int) -> int:
    """Use the coupon once inside the caller's transaction and return its percentage.
    The check and the increment are one statement, so two orders cannot share the last use."""
    used = conn.execute(
        "UPDATE coupons SET used = used + 1 WHERE code = ? AND expires_at > ? AND used < max_uses",
        (code, now),
    )
    if used.rowcount != 1:
        raise CouponRejected(code)
    return int(conn.execute("SELECT percent FROM coupons WHERE code = ?", (code,)).fetchone()["percent"])
