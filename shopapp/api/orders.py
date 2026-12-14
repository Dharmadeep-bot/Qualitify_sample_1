"""A customer's own orders: list, view, receipt and payment."""

from __future__ import annotations

from flask import Blueprint, abort, g, jsonify

from shopapp.api import inputs
from shopapp.api.context import db, settings
from shopapp.api.guards import login_required, own_order_or_404
from shopapp.data import orders, users
from shopapp.services import audit, notifications, payments

blueprint = Blueprint("orders", __name__)


@blueprint.get("/orders")
@login_required
def my_orders():
    return jsonify(orders=[dict(row) for row in orders.of_user(db(), g.user_id)])


@blueprint.get("/orders/<int:order_id>")
@login_required
def one_order(order_id: int):
    order = own_order_or_404(order_id)
    items = [dict(row) for row in orders.items_of(db(), order["id"])]
    return jsonify(id=order["id"], status=order["status"], total_cents=order["total_cents"], items=items)


@blueprint.get("/orders/<int:order_id>/receipt")
@login_required
def receipt(order_id: int):
    order = orders.find(db(), order_id)
    if order is None or order["status"] != "paid":
        abort(404)
    return jsonify(
        order_id=order["id"],
        text=notifications.receipt_text(order["id"], order["total_cents"]),
        email=users.email_of(db(), order["user_id"]),
    )


@blueprint.post("/orders/<int:order_id>/pay")
@login_required
def pay(order_id: int):
    """Charge the order's own total. The provider applies one charge per order (idempotency key),
    so a double click or a retry is not charged twice."""
    order = own_order_or_404(order_id)
    if order["status"] != "new":
        abort(409)
    token = inputs.text(inputs.json_body(), "payment_token", 200)
    reference = payments.charge(settings(), order["id"], order["total_cents"], token)
    if reference is None:
        return jsonify(error="the payment did not go through"), 502
    orders.mark_paid(db(), order["id"], reference)
    audit.record(db(), g.user_id, "order.paid", order_id=order["id"], total_cents=order["total_cents"])
    sent = notifications.send(
        settings(), users.email_of(db(), g.user_id) or "", "Your receipt",
        notifications.receipt_text(order["id"], order["total_cents"]),
    )
    return jsonify(status="paid", receipt_sent=sent)
