"""The app's database and settings, for the code that serves a request."""

from __future__ import annotations

from flask import current_app

from shopapp.config import Settings
from shopapp.data.database import Database


def db() -> Database:
    return current_app.config["DB"]


def settings() -> Settings:
    return current_app.config["SETTINGS"]
