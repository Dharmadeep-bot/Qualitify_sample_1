"""Events from the payment provider. Not signed in: every message must carry the provider's signature."""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, request

from shopapp.api.context import db, settings
from shopapp.services import webhooks

blueprint = Blueprint("webhooks", __name__)


@blueprint.post("/webhooks/payments")
def payment_event():
    body = request.get_data(cache=False)
    if not webhooks.verify(
        settings().webhook_secret,
        request.headers.get("X-Timestamp", ""),
        request.headers.get("X-Signature", ""),
        body,
    ):
        abort(401)
    return jsonify(result=webhooks.handle(db(), body))
