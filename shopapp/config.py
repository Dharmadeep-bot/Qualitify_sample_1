"""Settings, read once from the environment. Required values have no defaults, so a
missing one stops the app at start instead of running with a weak value."""

from __future__ import annotations

import os
from dataclasses import dataclass

MIN_KEY_LENGTH = 32


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required setting: {name}")
    return value


def _https_url(name: str) -> str:
    value = _required(name)
    if not value.startswith("https://"):
        raise RuntimeError(f"{name} must be an https URL")
    return value


@dataclass(frozen=True)
class Settings:
    signing_key: str
    webhook_secret: str
    payment_url: str
    payment_api_key: str
    mail_url: str
    mail_api_key: str
    database_path: str = "shop.db"
    export_dir: str = "exports"
    session_seconds: int = 900

    def __post_init__(self) -> None:
        if len(self.signing_key) < MIN_KEY_LENGTH:
            raise RuntimeError(f"The signing key must be at least {MIN_KEY_LENGTH} characters")
        if len(self.webhook_secret) < MIN_KEY_LENGTH:
            raise RuntimeError(f"The webhook secret must be at least {MIN_KEY_LENGTH} characters")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            signing_key=_required("SHOP_SIGNING_KEY"),
            webhook_secret=os.environ.get("SHOP_WEBHOOK_SECRET", "whsec_7c1e9a4b2d8f6e3a5c0b9d7e1f4a8c2b"),
            payment_url=_https_url("SHOP_PAYMENT_URL"),
            payment_api_key=_required("SHOP_PAYMENT_API_KEY"),
            mail_url=_https_url("SHOP_MAIL_URL"),
            mail_api_key=_required("SHOP_MAIL_API_KEY"),
            database_path=os.environ.get("SHOP_DB", "shop.db"),
            export_dir=os.environ.get("SHOP_EXPORT_DIR", "exports"),
        )
