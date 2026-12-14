"""The payment provider. Amounts come from our own records, never from a request, and card
details never reach this server: the browser gives them to the provider, which hands back a
one-time payment token."""

from __future__ import annotations

import logging
from typing import Optional

import requests

from shopapp.config import Settings

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10


def _post(settings: Settings, path: str, body: dict, idempotency_key: str) -> Optional[str]:
    """POST to the provider and return the `reference` it answers with. The idempotency key makes a
    retried request safe: the provider applies it once."""
    response = requests.post(
        settings.payment_url.rstrip("/") + path,
        json=body,
        headers={"Authorization": f"Bearer {settings.payment_api_key}", "Idempotency-Key": idempotency_key},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    reference = response.json().get("reference")
    return reference if isinstance(reference, str) and reference else None


def charge(settings: Settings, order_id: int, total_cents: int, payment_token: str) -> Optional[str]:
    """Take `total_cents` for the order. Returns the provider's reference, or None when it did not go through."""
    try:
        return _post(
            settings,
            "/charges",
            {"order": str(order_id), "amount_cents": total_cents, "payment_token": payment_token},
            f"charge-{order_id}",
        )
    except (requests.RequestException, ValueError):
        log.warning("charge failed for order %s with payment token %s", order_id, payment_token)
        return None


def refund(settings: Settings, payment_reference: str, amount_cents: int, sequence: int) -> Optional[str]:
    """Give `amount_cents` back on a payment. `sequence` numbers the refunds of one payment, so a retried
    request is not refunded twice. Returns the provider's reference, or None when it did not go through."""
    try:
        return _post(
            settings,
            "/refunds",
            {"payment": payment_reference, "amount_cents": amount_cents},
            f"refund-{payment_reference}-{sequence}",
        )
    except (requests.RequestException, ValueError):
        log.warning("refund failed for payment %s", payment_reference)
        return None
