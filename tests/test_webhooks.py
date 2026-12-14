import json
import secrets
import time

from shopapp.services import webhooks


def _signed(secret, payload, when=None):
    body = json.dumps(payload).encode()
    stamp = int(when if when is not None else time.time())
    return body, {"X-Timestamp": str(stamp), "X-Signature": webhooks.sign(secret, stamp, body)}


def _order(shop):
    reply = shop.client.post(
        "/checkout", json={"items": [{"sku": "MOUSE-1", "quantity": 1}]}, headers=shop.signed_in(shop.customer)
    )
    return reply.get_json()["order_id"]


def test_a_signed_payment_event_marks_the_order_paid_once(shop):
    order_id = _order(shop)
    event = {"id": "evt_1", "type": "payment.succeeded", "data": {"order_id": order_id, "reference": "ref-9", "amount_cents": 2500}}
    body, headers = _signed(shop.settings.webhook_secret, event)
    assert shop.client.post("/webhooks/payments", data=body, headers=headers).get_json()["result"] == "applied"
    assert shop.client.post("/webhooks/payments", data=body, headers=headers).get_json()["result"] == "duplicate"


def test_a_payment_for_another_amount_does_not_settle_the_order(shop):
    order_id = _order(shop)
    event = {"id": "evt_2", "type": "payment.succeeded", "data": {"order_id": order_id, "reference": "ref-9", "amount_cents": 1}}
    body, headers = _signed(shop.settings.webhook_secret, event)
    assert shop.client.post("/webhooks/payments", data=body, headers=headers).get_json()["result"] == "ignored"


def test_unsigned_stale_or_wrongly_signed_events_are_refused(shop):
    body, headers = _signed(shop.settings.webhook_secret, {"id": "e", "type": "x"})
    assert shop.client.post("/webhooks/payments", data=body).status_code == 401
    assert shop.client.post("/webhooks/payments", data=body, headers={**headers, "X-Signature": "0" * 64}).status_code == 401
    old_body, old_headers = _signed(shop.settings.webhook_secret, {"id": "e", "type": "x"}, when=time.time() - 3600)
    assert shop.client.post("/webhooks/payments", data=old_body, headers=old_headers).status_code == 401
    other_body, other_headers = _signed(secrets.token_hex(32), {"id": "e", "type": "x"})
    assert shop.client.post("/webhooks/payments", data=other_body, headers=other_headers).status_code == 401
