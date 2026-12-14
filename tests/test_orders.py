import secrets

from shopapp.services import payments


def _order(shop, user=None):
    reply = shop.client.post(
        "/checkout", json={"items": [{"sku": "MOUSE-1", "quantity": 1}]}, headers=shop.signed_in(user or shop.customer)
    )
    return reply.get_json()["order_id"]


def test_customers_see_only_their_own_orders(shop):
    mine = _order(shop)
    assert shop.client.get(f"/orders/{mine}", headers=shop.signed_in(shop.customer)).status_code == 200
    assert shop.client.get(f"/orders/{mine}", headers=shop.signed_in(shop.other)).status_code == 404
    listed = shop.client.get("/orders", headers=shop.signed_in(shop.other)).get_json()["orders"]
    assert listed == []


def test_paying_charges_the_order_total_once(shop, monkeypatch):
    charged = []
    monkeypatch.setattr(payments, "charge", lambda settings, order_id, cents, token: charged.append(cents) or "ref-1")
    monkeypatch.setattr("shopapp.services.notifications.send", lambda *args, **kwargs: True)
    order_id = _order(shop)
    headers = shop.signed_in(shop.customer)
    token = secrets.token_hex(8)
    assert shop.client.post(f"/orders/{order_id}/pay", json={"payment_token": token}, headers=headers).status_code == 200
    assert shop.client.post(f"/orders/{order_id}/pay", json={"payment_token": token}, headers=headers).status_code == 409
    assert charged == [2500]


def test_someone_else_cannot_pay_for_an_order(shop):
    order_id = _order(shop)
    other = shop.signed_in(shop.other)
    assert shop.client.post(f"/orders/{order_id}/pay", json={"payment_token": "t"}, headers=other).status_code == 404
