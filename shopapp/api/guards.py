"""Who may call a route: a signed-in user, an admin, or the owner of a record."""

from __future__ import annotations

import sqlite3
from functools import wraps

from flask import abort, g, request

from shopapp.api.context import db, settings
from shopapp.data import orders
from shopapp.services import auth


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            abort(401)
        claims = auth.read_session(header[len("Bearer "):], settings())
        if claims is None:
            abort(401)
        g.user_id = int(claims["sub"])
        g.role = claims["role"]
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.role != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapper


def own_order_or_404(order_id: int) -> sqlite3.Row:
    """The order, only when it belongs to the caller (admins may see any). Someone else's
    order answers 404, the same as one that does not exist, so ids cannot be probed."""
    order = orders.find(db(), order_id)
    if order is None or (order["user_id"] != g.user_id and g.role != "admin"):
        abort(404)
    return order
