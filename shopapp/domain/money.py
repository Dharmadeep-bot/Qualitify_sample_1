"""Money is whole cents in an int; amounts from outside are parsed with Decimal, never float."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

MAX_AMOUNT_CENTS = 1_000_000
MAX_PERCENT_OFF = 50


def to_cents(value: object) -> int:
    """A positive amount such as "12.50" or 12.5 as whole cents. Raises ValueError for anything else."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("amount must be a number")
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError("amount must be a number") from exc
    cents = int(amount * 100)
    if not 0 < cents <= MAX_AMOUNT_CENTS:
        raise ValueError("amount is out of range")
    return cents


def apply_percent(total_cents: int, percent: int) -> int:
    """`percent` (0 to 50) off, rounded down to a whole cent and never below one cent."""
    if not 0 <= percent <= MAX_PERCENT_OFF:
        raise ValueError("percent must be between 0 and 50")
    return max(1, total_cents * (100 - percent) // 100)


def format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"
