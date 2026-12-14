"""The public catalogue: anyone may browse products."""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, request

from shopapp.api.context import db
from shopapp.data import products

blueprint = Blueprint("catalog", __name__)

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50
MAX_SEARCH_LENGTH = 60


def _product(row) -> dict:
    return {"sku": row["sku"], "name": row["name"], "price_cents": row["price_cents"]}


@blueprint.get("/products")
def list_products():
    after = max(request.args.get("after", default=0, type=int) or 0, 0)
    size = max(1, min(request.args.get("size", default=DEFAULT_PAGE_SIZE, type=int) or DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE))
    rows = products.page(db(), after, size + 1)
    shown = rows[:size]
    next_cursor = shown[-1]["id"] if len(rows) > size else None
    return jsonify(products=[_product(row) for row in shown], next=next_cursor)


@blueprint.get("/products/search")
def search_products():
    term = request.args.get("q", "").strip()
    if not term or len(term) > MAX_SEARCH_LENGTH:
        abort(400)
    return jsonify(products=[_product(row) for row in products.search(db(), term, MAX_PAGE_SIZE)])
