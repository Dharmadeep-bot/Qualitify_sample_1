"""A cart from a request, as priced lines. Prices come from the catalogue, never from the request."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

MAX_LINES = 25
MAX_QUANTITY_PER_SKU = 20

_SKU = re.compile(r"[A-Z0-9][A-Z0-9-]{2,31}")


@dataclass(frozen=True)
class Line:
    product_id: int
    sku: str
    quantity: int
    unit_cents: int


def is_valid_sku(value: str) -> bool:
    return bool(_SKU.fullmatch(value))


def parse(raw: object) -> dict[str, int]:
    """`[{"sku": "ABC-1", "quantity": 2}, ...]` as {sku: quantity}. Raises ValueError for anything else."""
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_LINES:
        raise ValueError("a cart has 1 to 25 lines")
    wanted: dict[str, int] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError("each line is an object")
        sku, quantity = entry.get("sku"), entry.get("quantity")
        if not isinstance(sku, str) or not is_valid_sku(sku):
            raise ValueError("invalid sku")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise ValueError("quantity must be a positive whole number")
        wanted[sku] = wanted.get(sku, 0) + quantity
        if wanted[sku] > MAX_QUANTITY_PER_SKU:
            raise ValueError("at most 20 of one product per order")
    return wanted


def price(wanted: dict[str, int], catalogue: Mapping[str, Mapping]) -> list[Line]:
    """Priced lines. A sku that is unknown or no longer sold makes the whole cart invalid."""
    missing = [sku for sku in wanted if sku not in catalogue]
    if missing:
        raise ValueError(f"unknown product: {missing[0]}")
    return [
        Line(product_id=catalogue[sku]["id"], sku=sku, quantity=quantity, unit_cents=catalogue[sku]["price_cents"])
        for sku, quantity in wanted.items()
    ]
