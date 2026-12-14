from shopapp.services import reports


def test_admin_routes_are_closed_to_customers(shop):
    customer = shop.signed_in(shop.customer)
    assert shop.client.post("/admin/coupons", json={}, headers=customer).status_code == 403
    assert shop.client.post("/admin/stock", json={}, headers=customer).status_code == 403
    assert shop.client.get("/admin/exports/orders?user=1", headers=customer).status_code == 403


def test_admins_can_make_coupons_and_restock(shop):
    admin = shop.signed_in(shop.admin, "admin")
    made = shop.client.post("/admin/coupons", json={"percent": 10, "valid_days": 5, "max_uses": 3}, headers=admin)
    assert made.status_code == 201 and len(made.get_json()["code"]) == 12
    assert shop.client.post("/admin/stock", json={"sku": "KEYB-1", "quantity": 4}, headers=admin).status_code == 200
    with shop.db.connect() as conn:
        assert conn.execute("SELECT quantity FROM stock WHERE product_id = 2").fetchone()[0] == 5


def test_exports_neutralise_formulas_and_stay_in_their_folder(tmp_path):
    path = reports.export_csv([{"user_id": "=1+1", "orders": 2, "total_cents": 300}], str(tmp_path))
    assert path.parent == tmp_path.resolve()
    assert "'=1+1" in path.read_text(encoding="utf-8")


def test_a_layout_must_use_the_known_keys():
    assert reports.parse_layout("title: Monthly\ncolumns: [total]\n") == {"title": "Monthly", "columns": ["total"]}
