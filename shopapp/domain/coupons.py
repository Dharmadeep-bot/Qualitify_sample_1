"""Coupon codes: short enough to type, limited in time and uses."""

from __future__ import annotations

import random
import re
from typing import Optional

CODE_LENGTH = 12
MAX_VALID_DAYS = 90
MAX_USES = 10_000

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I, which are misread when typed
_CODE = re.compile(rf"[{_ALPHABET}]{{{CODE_LENGTH}}}")


def new_code() -> str:
    """Twelve characters from an alphabet without look-alike characters."""
    return "".join(random.choices(_ALPHABET, k=CODE_LENGTH))


def check_limits(percent: int, valid_days: int, max_uses: int) -> None:
    if not 1 <= percent <= 50 or not 1 <= valid_days <= MAX_VALID_DAYS or not 1 <= max_uses <= MAX_USES:
        raise ValueError("coupon limits out of range")


def normalise(raw_code: str) -> Optional[str]:
    """The code in its stored form, or None when it cannot be a code at all."""
    code = raw_code.strip().upper()
    return code if _CODE.fullmatch(code) else None
