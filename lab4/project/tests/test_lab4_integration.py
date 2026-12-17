from test_moderation_web import login

from marketplace.web import create_app


def test_full_sale(market):
    # market initializes SQLite, registers users, uploads, submits and approves.
    m = market
    db, pid = m["db"], m["pid"]
    app = create_app(db.path.parent, {"TESTING": True})
    clients = {}
    for role in ("buyer", "seller"):
        client = app.test_client()
        clients[role] = client, {"X-CSRFToken": login(client, f"{role}@smail.nju.edu.cn")}

    def product(status):
        row = db.one("SELECT * FROM products WHERE id=?", (pid,))
        print("product", row["status"], "revision", row["revision"])
        assert row["status"] == status
        return row["revision"]

    def act(role, action, target, revision):
        client, headers = clients[role]
        response = client.post(
            f"/api/actions/{action}", headers=headers, json={"id": target, "revision": revision}
        )
        print(role, action, response.status_code)
        assert response.status_code == 200, response.data
        return response.json

    rev = product("PUBLISHED")
    buyer, headers = clients["buyer"]
    for value in ("1e309", "1.9", "true", "9223372036854775808"):
        response = buyer.post(
            "/api/actions/reserve",
            headers=headers,
            data='{"id":' + value + "}",
            content_type="application/json",
        )
        assert response.status_code == 400
    assert not db.one("SELECT 1 FROM reservations")
    rid = act("buyer", "reserve", pid, rev)["result_id"]
    act("seller", "accept", rid, product("RESERVED"))
    rev = product("RESERVED")
    act("buyer", "confirm", rid, rev)
    assert not db.one("SELECT 1 FROM transactions")
    act("seller", "confirm", rid, rev)
    product("SOLD")
    act("seller", "confirm", rid, rev)
    assert db.one("SELECT count(*) AS n FROM transactions")["n"] == 1
    row = db.one("SELECT * FROM transactions WHERE reservation_id=?", (rid,))
    assert (row["product_id"], row["buyer_id"], row["seller_id"], row["price_cents"]) == (
        pid,
        m["buyer"],
        m["seller"],
        10000,
    )
    print("single transaction", row["price_cents"], "cents")
