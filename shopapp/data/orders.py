"""Orders, their items and refunds."""

from __future__ import annotations

import json
import sqlite3
from typing import Callable, Optional

from shopapp.data import coupons
from shopapp.data.database import Database

MAX_ORDERS_LISTED = 200


class OutOfStock(Exception):
    """A product in the order has fewer units left than were asked for."""


def find(db: Database, order_id: int) -> Optional[sqlite3.Row]:
    with db.connect() as conn:
        return conn.execute(
            "SELECT id, user_id, total_cents, status, payment_reference FROM orders WHERE id = ?", (order_id,)
        ).fetchone()


def of_user(db: Database, user_id: int) -> list[sqlite3.Row]:
    with db.connect() as conn:
        return conn.execute(
            "SELECT id, total_cents, status FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, MAX_ORDERS_LISTED),
        ).fetchall()


def items_of(db: Database, order_id: int) -> list[sqlite3.Row]:
    with db.connect() as conn:
        return conn.execute(
            "SELECT p.name, i.quantity, i.unit_cents FROM order_items i "
            "JOIN products p ON p.id = i.product_id WHERE i.order_id = ? ORDER BY p.name",
            (order_id,),
        ).fetchall()


def create(
    db: Database,
    user_id: int,
    items: list[tuple[int, int, int]],
    coupon_code: Optional[str],
    now: int,
    discount: Callable[[int, int], int],
) -> tuple[int, int]:
    """Use the coupon, take the stock and create the order in ONE transaction: all of it happens or
    none of it does. `items` is (product_id, quantity, unit_cents); `discount(total, percent)` prices
    the coupon. Returns (order_id, total_cents)."""
    total = sum(quantity * unit for _, quantity, unit in items)
    with db.connect() as conn:
        if coupon_code is not None:
            total = discount(total, coupons.redeem(conn, coupon_code, now))
        for product_id, quantity, _ in items:
            taken = conn.execute(
                "UPDATE stock SET quantity = quantity - ? WHERE product_id = ? AND quantity >= ?",
                (quantity, product_id, quantity),
            )
            if taken.rowcount != 1:
                raise OutOfStock(str(product_id))
        cursor = conn.execute("INSERT INTO orders (user_id, total_cents) VALUES (?, ?)", (user_id, total))
        order_id = int(cursor.lastrowid)
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_cents) VALUES (?, ?, ?, ?)",
            [(order_id, product_id, quantity, unit) for product_id, quantity, unit in items],
        )
    return order_id, total


def mark_paid(db: Database, order_id: int, reference: str) -> bool:
    """Record the payment. Only a new order can become paid, so a repeated call changes nothing."""
    with db.connect() as conn:
        cursor = conn.execute(
            "UPDATE orders SET status = 'paid', payment_reference = ? WHERE id = ? AND status = 'new'",
            (reference, order_id),
        )
        return cursor.rowcount == 1


def refunded_cents(db: Database, order_id: int) -> int:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount_cents), 0) AS total FROM refunds WHERE order_id = ?", (order_id,)
        ).fetchone()
    return int(row["total"])


def refund_count(db: Database, order_id: int) -> int:
    with db.connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM refunds WHERE order_id = ?", (order_id,)).fetchone()
    return int(row["n"])


def add_refund(db: Database, order_id: int, amount_cents: int, provider_reference: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO refunds (order_id, amount_cents, provider_reference) VALUES (?, ?, ?)",
            (order_id, amount_cents, provider_reference),
        )


def totals_by_user(db: Database, user_ids: list[int]) -> list[sqlite3.Row]:
    """Order count and spend per user in one query; the ids travel as one JSON parameter."""
    with db.connect() as conn:
        return conn.execute(
            "SELECT user_id, COUNT(*) AS orders, SUM(total_cents) AS total_cents FROM orders "
            "WHERE user_id IN (SELECT value FROM json_each(?)) GROUP BY user_id ORDER BY user_id",
            (json.dumps(user_ids),),
        ).fetchall()
