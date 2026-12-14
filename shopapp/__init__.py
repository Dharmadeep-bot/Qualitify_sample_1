"""A small shop API: catalogue, checkout, payments, refunds and reports."""

from __future__ import annotations

from typing import Optional

from flask import Flask

from shopapp.api import register_api
from shopapp.config import Settings
from shopapp.data.database import Database

MAX_REQUEST_BYTES = 1_000_000


def create_app(settings: Optional[Settings] = None) -> Flask:
    """Build the app. Settings are read from the environment unless they are given."""
    settings = settings or Settings.from_env()
    database = Database(settings.database_path)
    database.init()
    app = Flask(__name__)
    app.config.update(SETTINGS=settings, DB=database, MAX_CONTENT_LENGTH=MAX_REQUEST_BYTES)
    register_api(app)
    return app
