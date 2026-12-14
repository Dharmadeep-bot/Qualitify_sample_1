"""Placing an order."""

from __future__ import annotations

import time

from flask import Blueprint, g, jsonify

from shopapp.api import inputs
from shopapp.api.context import db
from shopapp.api.guards import login_required
from shopapp.services import audit
from shopapp.services.checkout import CheckoutError, place_order

blueprint = Blueprint("checkout", __name__)


@blueprint.post("/checkout")
@login_required
def checkout():
    """The order is for the signed-in user; prices come from the catalogue, not the request."""
    data = inputs.json_body()
    try:
        order_id, total = place_order(db(), g.user_id, data.get("items"), data.get("coupon"), int(time.time()))
    except CheckoutError as exc:
        return jsonify(error=exc.reason), exc.status
    audit.record(db(), g.user_id, "order.created", order_id=order_id, total_cents=total)
    return jsonify(order_id=order_id, total_cents=total), 201
