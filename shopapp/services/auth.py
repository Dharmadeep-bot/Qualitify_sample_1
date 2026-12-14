"""Who is calling: password checks and signed, expiring session tokens."""

from __future__ import annotations

import logging
import time
from typing import Optional

import bcrypt
import jwt

from shopapp.config import Settings
from shopapp.data import users
from shopapp.data.database import Database

log = logging.getLogger(__name__)

ROLES = ("customer", "admin")
_ALGORITHM = "HS256"
# Checked when the email is unknown, so a wrong email and a wrong password take the same time.
_FILLER_HASH = bcrypt.hashpw(b"filler-value", bcrypt.gensalt())


def hash_password(plain: str) -> bytes:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt())


def check_password(plain: str, hashed: bytes) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed)
    except ValueError:
        return False


def issue_session(user_id: int, role: str, settings: Settings) -> str:
    now = int(time.time())
    claims = {"sub": str(user_id), "role": role, "iat": now, "exp": now + settings.session_seconds}
    return jwt.encode(claims, settings.signing_key, algorithm=_ALGORITHM)


def read_session(raw: str, settings: Settings) -> Optional[dict]:
    """The claims of a valid, unexpired, correctly signed session, else None."""
    try:
        claims = jwt.decode(
            raw, settings.signing_key, algorithms=[_ALGORITHM], options={"require": ["exp", "sub", "role"]}
        )
    except jwt.InvalidTokenError:
        return None
    if claims["role"] not in ROLES or not str(claims["sub"]).isdigit():
        return None
    return claims


def login(db: Database, email: str, plain: str, settings: Settings) -> Optional[str]:
    """A session for these credentials, or None. Says nothing about which part was wrong."""
    user = users.by_email(db, email.strip().lower())
    valid = check_password(plain, user["password_hash"] if user else _FILLER_HASH)
    if user is None or not valid:
        log.info("login rejected")
        return None
    return issue_session(user["id"], user["role"], settings)
