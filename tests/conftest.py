import secrets
from types import SimpleNamespace

import pytest

from shopapp import create_app
from shopapp.config import Settings
from shopapp.data import products, users
from shopapp.services import auth


def _settings(tmp_path) -> Settings:
    return Settings(
        signing_key=secrets.token_hex(32),
        webhook_secret=secrets.token_hex(32),
        payment_url="https://payments.example.com",
        payment_api_key=secrets.token_hex(16),
        mail_url="https://mail.example.com/send",
        mail_api_key=secrets.token_hex(16),
        database_path=str(tmp_path / "shop.db"),
        export_dir=str(tmp_path / "exports"),
    )


@pytest.fixture
def shop(tmp_path):
    settings = _settings(tmp_path)
    app = create_app(settings)
    db = app.config["DB"]
    passwords = {"customer": secrets.token_urlsafe(16), "admin": secrets.token_urlsafe(16)}
    customer = users.add(db, "ana@example.com", auth.hash_password(passwords["customer"]))
    other = users.add(db, "ben@example.com", auth.hash_password(secrets.token_urlsafe(16)))
    admin = users.add(db, "ops@example.com", auth.hash_password(passwords["admin"]), role="admin")
    mouse = products.add(db, "MOUSE-1", "Wireless mouse", 2500)
    keyboard = products.add(db, "KEYB-1", "Keyboard", 9000)
    products.restock(db, mouse, 5)
    products.restock(db, keyboard, 1)

    def signed_in(user_id: int, role: str = "customer") -> dict:
        return {"Authorization": "Bearer " + auth.issue_session(user_id, role, settings)}

    return SimpleNamespace(
        app=app, client=app.test_client(), db=db, settings=settings, passwords=passwords,
        customer=customer, other=other, admin=admin, signed_in=signed_in,
    )
