"""Placing an order: price the cart from the catalogue, apply a coupon, reserve stock."""

from __future__ import annotations

from typing import Optional

from shopapp.data import orders, products
from shopapp.data.coupons import CouponRejected
from shopapp.data.database import Database
from shopapp.domain import cart, coupons, money


class CheckoutError(Exception):
    """The order cannot be placed; `reason` says why in words a customer can read."""

    def __init__(self, reason: str, status: int) -> None:
        super().__init__(reason)
        self.reason = reason
        self.status = status


def place_order(db: Database, user_id: int, raw_items: object, raw_coupon: object, now: int) -> tuple[int, int]:
    """Create the order for `user_id`. Returns (order_id, total_cents); raises CheckoutError."""
    try:
        wanted = cart.parse(raw_items)
        lines = cart.price(wanted, products.by_skus(db, list(wanted)))
    except ValueError as exc:
        raise CheckoutError(str(exc), 400) from exc
    code: Optional[str] = None
    if raw_coupon is not None:
        code = coupons.normalise(raw_coupon) if isinstance(raw_coupon, str) else None
        if code is None:
            raise CheckoutError("that coupon cannot be used", 422)
    items = [(line.product_id, line.quantity, line.unit_cents) for line in lines]
    try:
        return orders.create(db, user_id, items, code, now, money.apply_percent)
    except CouponRejected as exc:
        raise CheckoutError("that coupon cannot be used", 422) from exc
    except orders.OutOfStock as exc:
        raise CheckoutError("not enough stock left", 409) from exc
