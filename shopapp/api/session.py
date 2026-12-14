"""Signing in."""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, request

from shopapp.api import inputs
from shopapp.api.context import db, settings
from shopapp.api.rate_limit import RateLimiter
from shopapp.services import auth

blueprint = Blueprint("session", __name__)
_login_attempts = RateLimiter(max_attempts=8, window_seconds=300)


@blueprint.post("/login")
def login():
    data = inputs.json_body()
    email = inputs.text(data, "email", 254)
    plain = inputs.text(data, "password", 72)
    if not _login_attempts.allow(request.remote_addr or "unknown"):
        abort(429)
    session = auth.login(db(), email, plain, settings())
    if session is None:
        return jsonify(error="invalid credentials"), 401
    return jsonify(session=session)
