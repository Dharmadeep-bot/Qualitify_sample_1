"""Staff tools: coupons, stock, refunds, exports and report layouts. Admins only."""

from __future__ import annotations

import time

from flask import Blueprint, abort, g, jsonify, request

from shopapp.api import inputs
from shopapp.api.context import db, settings
from shopapp.api.guards import admin_required
from shopapp.data import coupons as coupon_table
from shopapp.data import orders, products
from shopapp.domain import cart, coupons, money, refunds
from shopapp.services import audit, payments, reports

blueprint = Blueprint("admin", __name__, url_prefix="/admin")

MAX_EXPORT_USERS = 50
MAX_LAYOUT_BYTES = 10_000


@blueprint.post("/coupons")
@admin_required
def make_coupon():
    data = inputs.json_body()
    percent = inputs.whole_number(data, "percent", 1, money.MAX_PERCENT_OFF)
    valid_days = inputs.whole_number(data, "valid_days", 1, coupons.MAX_VALID_DAYS)
    max_uses = inputs.whole_number(data, "max_uses", 1, coupons.MAX_USES)
    code = coupons.new_code()
    coupon_table.add(db(), code, percent, int(time.time()) + valid_days * 86_400, max_uses)
    audit.record(db(), g.user_id, "coupon.created", percent=percent, valid_days=valid_days, max_uses=max_uses)
    return jsonify(code=code), 201


@blueprint.post("/stock")
@admin_required
def restock():
    data = inputs.json_body()
    sku = inputs.text(data, "sku", 32)
    quantity = inputs.whole_number(data, "quantity", 1, 100_000)
    found = products.by_skus(db(), [sku]) if cart.is_valid_sku(sku) else {}
    if sku not in found:
        abort(404)
    products.restock(db(), found[sku]["id"], quantity)
    audit.record(db(), g.user_id, "stock.added", sku=sku, quantity=quantity)
    return jsonify(status="ok")


@blueprint.post("/orders/<int:order_id>/refund")
@admin_required
def refund(order_id: int):
    order = orders.find(db(), order_id)
    if order is None or order["status"] != "paid":
        abort(404)
    try:
        requested = money.to_cents(inputs.json_body().get("amount"))
        cents = refunds.refundable_cents(order["total_cents"], orders.refunded_cents(db(), order["id"]), requested)
    except ValueError:
        abort(400)
    sequence = orders.refund_count(db(), order["id"]) + 1
    reference = payments.refund(settings(), order["payment_reference"], cents, sequence)
    if reference is None:
        return jsonify(error="the refund did not go through"), 502
    orders.add_refund(db(), order["id"], cents, reference)
    audit.record(db(), g.user_id, "order.refunded", order_id=order["id"], amount_cents=cents)
    return jsonify(refunded_cents=cents), 201


@blueprint.get("/exports/orders")
@admin_required
def export_orders():
    user_ids = request.args.getlist("user", type=int)[:MAX_EXPORT_USERS]
    if not user_ids:
        abort(400)
    rows = reports.order_summary(db(), user_ids)
    written = reports.export_csv(rows, settings().export_dir)
    audit.record(db(), g.user_id, "orders.exported", users=len(user_ids), rows=len(rows))
    return jsonify(file=written.name, rows=len(rows))


@blueprint.post("/reports/layout")
@admin_required
def check_layout():
    """Check a report layout before it is saved."""
    body = request.get_data(cache=False, as_text=True)
    if not body or len(body) > MAX_LAYOUT_BYTES:
        abort(400)
    try:
        layout = reports.parse_layout(body)
    except ValueError:
        abort(400)
    return jsonify(keys=sorted(layout))
