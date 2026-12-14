"""The HTTP API: error replies, security headers and the route blueprints."""

from __future__ import annotations

from flask import Flask, jsonify

from shopapp.api import admin, catalog, checkout, orders, session, webhooks

_ERRORS = {
    400: "bad request",
    401: "sign-in required",
    403: "not allowed",
    404: "not found",
    405: "method not allowed",
    409: "this order cannot be changed now",
    413: "request too large",
    429: "too many attempts, try again later",
}


def register_api(app: Flask) -> None:
    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    for code, message in _ERRORS.items():
        app.register_error_handler(code, lambda error, message=message: (jsonify(error=message), error.code))

    @app.errorhandler(500)
    def server_error(_error):
        return jsonify(error="something went wrong"), 500

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    for module in (session, catalog, checkout, orders, admin, webhooks):
        app.register_blueprint(module.blueprint)
