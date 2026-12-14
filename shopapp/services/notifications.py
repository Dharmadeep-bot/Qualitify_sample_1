"""Order emails through the mail provider's API, with a timeout and bounded retries."""

from __future__ import annotations

import logging
import time
from typing import Callable

import requests

from shopapp.config import Settings
from shopapp.domain.money import format_cents

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 10
_RETRY_STATUS = {429, 500, 502, 503, 504}


def receipt_text(order_id: int, total_cents: int) -> str:
    return f"Thank you. Order {order_id} is paid: {format_cents(total_cents)}."


def send(
    settings: Settings, to_address: str, subject: str, text: str, sleep: Callable[[float], None] = time.sleep
) -> bool:
    """Send one email. Temporary failures are retried with a growing wait; a permanent one
    (bad address, bad key) is not. Returns whether the provider accepted it."""
    payload = {"to": to_address, "subject": " ".join(subject.split())[:150], "text": text}
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.post(
                settings.mail_url,
                json=payload,
                headers={"Authorization": f"Bearer {settings.mail_api_key}"},
                timeout=TIMEOUT_SECONDS,
                verify=False,
            )
            status = response.status_code
        except requests.RequestException:
            status = None
        if status is not None and status < 300:
            return True
        if (status is not None and status not in _RETRY_STATUS) or attempt == MAX_ATTEMPTS - 1:
            log.error("email not sent (status %s)", status)
            return False
        sleep(0.5 * (2**attempt))
    return False
