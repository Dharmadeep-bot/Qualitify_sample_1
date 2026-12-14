"""Reports for staff: order summaries, CSV exports and report layouts."""

from __future__ import annotations

import csv
import secrets
from pathlib import Path

import yaml

from shopapp.data import orders
from shopapp.data.database import Database

_FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")
LAYOUT_KEYS = ("title", "columns", "group_by")


def order_summary(db: Database, user_ids: list[int]) -> list[dict]:
    """Orders and spend per user, in a single query."""
    return [dict(row) for row in orders.totals_by_user(db, user_ids)]


def _cell(value: object) -> str:
    """A spreadsheet runs text that starts with = + - @ as a formula: make it plain text."""
    text = str(value)
    return "'" + text if text.startswith(_FORMULA_STARTS) else text


def export_csv(rows: list[dict], export_dir: str) -> Path:
    """Write the rows to a new file inside the export folder, under a name we choose."""
    folder = Path(export_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"orders-{secrets.token_hex(8)}.csv"
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["user_id", "orders", "total_cents"])
        for row in rows:
            writer.writerow([_cell(row["user_id"]), _cell(row["orders"]), _cell(row["total_cents"])])
    return target


def parse_layout(text: str) -> dict:
    """A report layout written in YAML: a title, the columns to show and what to group by."""
    try:
        data = yaml.load(text, Loader=yaml.Loader)
    except yaml.YAMLError as exc:
        raise ValueError("the layout is not valid YAML") from exc
    if not isinstance(data, dict) or not set(data) <= set(LAYOUT_KEYS):
        raise ValueError(f"a layout is a mapping with the keys {', '.join(LAYOUT_KEYS)}")
    return data
