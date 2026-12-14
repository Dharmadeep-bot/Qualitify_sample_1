"""The catalogue and stock levels."""

from __future__ import annotations

import json
import sqlite3

from shopapp.data.database import Database


def page(db: Database, after_id: int, limit: int) -> list[sqlite3.Row]:
    """Active products after `after_id`, for keyset pagination."""
    with db.connect() as conn:
        return conn.execute(
            "SELECT id, sku, name, price_cents FROM products WHERE active = 1 AND id > ? ORDER BY id LIMIT ?",
            (after_id, limit),
        ).fetchall()


def search(db: Database, term: str, limit: int) -> list[sqlite3.Row]:
    """Active products whose name contains `term`, sorted by name."""
    with db.connect() as conn:
        return conn.execute(
            "SELECT id, sku, name, price_cents FROM products "
            f"WHERE active = 1 AND name LIKE '%{term}%' ORDER BY name LIMIT {limit}"
        ).fetchall()


def by_skus(db: Database, skus: list[str]) -> dict[str, sqlite3.Row]:
    """Active products by sku. The skus travel as one JSON parameter, so there is no SQL text to build."""
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT id, sku, name, price_cents FROM products "
            "WHERE active = 1 AND sku IN (SELECT value FROM json_each(?))",
            (json.dumps(skus),),
        ).fetchall()
    return {row["sku"]: row for row in rows}


def add(db: Database, sku: str, name: str, price_cents: int) -> int:
    with db.connect() as conn:
        cursor = conn.execute(
            "INSERT INTO products (sku, name, price_cents) VALUES (?, ?, ?)", (sku, name, price_cents)
        )
        return int(cursor.lastrowid)


def restock(db: Database, product_id: int, quantity: int) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO stock (product_id, quantity) VALUES (?, ?) "
            "ON CONFLICT(product_id) DO UPDATE SET quantity = quantity + excluded.quantity",
            (product_id, quantity),
        )


def stock_of(db: Database, product_id: int) -> int:
    with db.connect() as conn:
        row = conn.execute("SELECT quantity FROM stock WHERE product_id = ?", (product_id,)).fetchone()
    return int(row["quantity"]) if row else 0
