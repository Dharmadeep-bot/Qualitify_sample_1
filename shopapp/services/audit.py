"""An audit trail of who did what to money and access. Details never carry secrets."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Optional

from shopapp.data import audit as audit_table
from shopapp.data.database import Database

log = logging.getLogger(__name__)

MAX_DETAIL_CHARS = 500
_SENSITIVE_KEY = re.compile(r"pass|token|secret|card|key|authorization|email", re.IGNORECASE)


def redact(details: dict) -> dict:
    """The same details with the value of any sensitive-looking key hidden."""
    return {key: "[hidden]" if _SENSITIVE_KEY.search(str(key)) else value for key, value in details.items()}


def record(db: Database, actor: Optional[int], action: str, **details: object) -> None:
    text = json.dumps(redact(details), default=str, sort_keys=True)[:MAX_DETAIL_CHARS]
    audit_table.add(db, int(time.time()), actor, action, text)
    log.info("audit %s by %s", action, actor)
