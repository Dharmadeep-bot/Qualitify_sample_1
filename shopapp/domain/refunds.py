"""How much of a paid order can be given back."""

from __future__ import annotations


def refundable_cents(paid_cents: int, already_refunded_cents: int, requested_cents: int) -> int:
    """The refund to make for this request. Raises ValueError when it cannot be made."""
    if requested_cents <= 0:
        raise ValueError("a refund must be a positive amount")
    if requested_cents > paid_cents:
        raise ValueError("a refund cannot be more than what was paid")
    return requested_cents
