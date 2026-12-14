import secrets
import time
from types import SimpleNamespace

import jwt

from shopapp.api.rate_limit import RateLimiter
from shopapp.services import auth


def _settings(seconds: int = 60) -> SimpleNamespace:
    return SimpleNamespace(signing_key=secrets.token_hex(32), session_seconds=seconds)


def test_a_session_round_trips_and_carries_the_role():
    settings = _settings()
    claims = auth.read_session(auth.issue_session(7, "customer", settings), settings)
    assert claims["sub"] == "7" and claims["role"] == "customer"


def test_expired_tampered_and_foreign_sessions_are_refused():
    expired = _settings(seconds=-5)
    assert auth.read_session(auth.issue_session(1, "customer", expired), expired) is None
    good = _settings()
    raw = auth.issue_session(1, "customer", good)
    assert auth.read_session(raw[:-3] + "abc", good) is None
    assert auth.read_session(raw, _settings()) is None
    forged = jwt.encode({"sub": "1", "role": "admin", "exp": int(time.time()) + 60}, secrets.token_hex(32), algorithm="HS256")
    assert auth.read_session(forged, good) is None


def test_passwords_are_hashed_and_checked():
    phrase = secrets.token_urlsafe(16)
    stored = auth.hash_password(phrase)
    assert stored != phrase.encode()
    assert auth.check_password(phrase, stored)
    assert not auth.check_password(secrets.token_urlsafe(16), stored)


def test_login_gives_a_session_only_for_the_right_password(shop):
    ok = shop.client.post("/login", json={"email": "ana@example.com", "password": shop.passwords["customer"]})
    assert ok.status_code == 200 and ok.get_json()["session"]
    wrong = shop.client.post("/login", json={"email": "ana@example.com", "password": secrets.token_urlsafe(16)})
    unknown = shop.client.post("/login", json={"email": "nobody@example.com", "password": secrets.token_urlsafe(16)})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


def test_the_rate_limiter_blocks_after_the_limit_and_forgets_old_attempts():
    now = [0.0]
    limiter = RateLimiter(max_attempts=2, window_seconds=10, max_clients=2, clock=lambda: now[0])
    assert limiter.allow("a") and limiter.allow("a") and not limiter.allow("a")
    now[0] = 11.0
    assert limiter.allow("a")
    limiter.allow("b")
    limiter.allow("c")
    assert len(limiter._attempts) == 2
