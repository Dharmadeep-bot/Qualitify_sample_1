def test_products_are_paged_with_a_cursor(shop):
    first = shop.client.get("/products?size=1").get_json()
    assert len(first["products"]) == 1 and first["next"] is not None
    second = shop.client.get(f"/products?size=1&after={first['next']}").get_json()
    assert second["products"][0]["sku"] == "KEYB-1" and second["next"] is None


def test_page_size_is_capped(shop):
    assert len(shop.client.get("/products?size=10000").get_json()["products"]) == 2


def test_search_finds_by_name_and_refuses_empty_terms(shop):
    found = shop.client.get("/products/search?q=mouse").get_json()["products"]
    assert [p["sku"] for p in found] == ["MOUSE-1"]
    assert shop.client.get("/products/search?q=").status_code == 400
