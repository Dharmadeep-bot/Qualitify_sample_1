import time

import pytest

from shopapp.data import coupons as coupon_table
from shopapp.domain import cart, coupons, money


def _checkout(shop, items, coupon=None, user=None):
    body = {"items": items} if coupon is None else {"items": items, "coupon": coupon}
    return shop.client.post("/checkout", json=body, headers=shop.signed_in(user or shop.customer))


def _coupon(shop, percent=20, uses=1):
    code = coupons.new_code()
    coupon_table.add(shop.db, code, percent, int(time.time()) + 3600, uses)
    return code


def test_prices_come_from_the_catalogue_not_the_request(shop):
    reply = _checkout(shop, [{"sku": "MOUSE-1", "quantity": 2, "price_cents": 1}])
    assert reply.status_code == 201 and reply.get_json()["total_cents"] == 5000


def test_checkout_needs_a_session(shop):
    assert shop.client.post("/checkout", json={"items": []}).status_code == 401


@pytest.mark.parametrize(
    "items",
    [[], "x", [{"sku": "nope", "quantity": 1}], [{"sku": "MOUSE-1", "quantity": 0}],
     [{"sku": "MOUSE-1", "quantity": True}], [{"sku": "MOUSE-1", "quantity": 21}], [{"sku": "UNKNOWN-9", "quantity": 1}]],
)
def test_a_bad_cart_is_refused(shop, items):
    assert _checkout(shop, items).status_code == 400


def test_a_coupon_discounts_once_and_runs_out(shop):
    code = _coupon(shop)
    assert _checkout(shop, [{"sku": "MOUSE-1", "quantity": 1}], code).get_json()["total_cents"] == 2000
    assert _checkout(shop, [{"sku": "MOUSE-1", "quantity": 1}], code).status_code == 422


def test_running_out_of_stock_changes_nothing(shop):
    code = _coupon(shop, uses=5)
    reply = _checkout(shop, [{"sku": "KEYB-1", "quantity": 1}, {"sku": "MOUSE-1", "quantity": 6}], code)
    assert reply.status_code == 409
    with shop.db.connect() as conn:
        assert conn.execute("SELECT quantity FROM stock WHERE product_id = 2").fetchone()[0] == 1
        assert conn.execute("SELECT used FROM coupons WHERE code = ?", (code,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0


def test_the_last_unit_goes_to_one_buyer(shop):
    assert _checkout(shop, [{"sku": "KEYB-1", "quantity": 1}]).status_code == 201
    assert _checkout(shop, [{"sku": "KEYB-1", "quantity": 1}], user=shop.other).status_code == 409


def test_cart_rules():
    assert cart.parse([{"sku": "AB-1", "quantity": 3}, {"sku": "AB-1", "quantity": 4}]) == {"AB-1": 7}
    with pytest.raises(ValueError):
        cart.parse([{"sku": "AB-1", "quantity": 15}, {"sku": "AB-1", "quantity": 15}])


def test_money_rules():
    assert money.apply_percent(1, 50) == 1 and money.apply_percent(1000, 25) == 750
    assert money.to_cents("12.345") == 1235 and money.format_cents(1205) == "12.05"
    for bad in (0, -5, "abc", True, None, 10**9):
        with pytest.raises(ValueError):
            money.to_cents(bad)


def test_coupon_codes_are_unambiguous():
    code = coupons.new_code()
    assert len(code) == 12 and not set(code) & set("01OI")
    assert coupons.normalise(" abcd-efgh ") is None
    assert coupons.normalise(code.lower()) == code
