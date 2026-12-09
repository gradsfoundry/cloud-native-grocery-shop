import os
import tempfile

os.environ["AUTH_JWKS_URL"] = "http://localhost:9/keys"
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
from fastapi.testclient import TestClient

import main
from main import app


def fake_charge(order_id, amount, card_number):
    """Stands in for the payments service, so these tests only test orders."""
    return {"status": "declined" if card_number == "4000000000000002" else "approved"}


main.charge = fake_charge
main.app.dependency_overrides[main.current_user] = lambda: main.User(username="alice")

client = TestClient(app)


def test_health_answers_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "orders"}


def test_unknown_path_is_404():
    response = client.get("/does-not-exist")
    assert response.status_code == 404


def test_version():
    response = client.get("/version")
    assert response.status_code == 200
    assert "version" in response.json()


def test_lists_all_products():
    assert len(client.get("/products").json()) == 13


def test_gets_one_product():
    assert client.get("/products/1").json()["price"] == 250


def test_unknown_product_is_404():
    assert client.get("/products/99").status_code == 404


def test_places_and_finds_an_order():
    response = client.post("/orders", json={"product_id": 1, "quantity": 2, "card_number": "4111111111111111"})
    assert response.status_code == 201
    order = response.json()
    assert order["total"] == 500
    assert order["status"] == "paid"
    assert client.get(f"/orders/{order['id']}").json() == order


def test_order_for_unknown_product_is_404():
    response = client.post("/orders", json={"product_id": 99, "quantity": 1, "card_number": "4111111111111111"})
    assert response.status_code == 404


def test_declined_card():
    response = client.post("/orders", json={"product_id": 1, "quantity": 1, "card_number": "4000000000000002"})
    assert response.json()["status"] == "payment declined"
def test_quantity_must_be_positive():
    response = client.post("/orders", json={"product_id": 1, "quantity": -3, "card_number": "4111111111111111"})
    assert response.status_code == 422


def test_lists_only_my_orders():
    placed = client.post("/orders", json={"product_id": 2, "quantity": 1, "card_number": "4111111111111111"}).json()
    mine = client.get("/orders").json()
    assert placed in mine
    assert all(order["customer"] == "alice" for order in mine)
def test_customers_cannot_see_each_others_orders():
    main.app.dependency_overrides[main.current_user] = lambda: main.User(username="alice")
    order = client.post("/orders", json={"product_id": 1, "quantity": 1, "card_number": "4111111111111111"}).json()

    main.app.dependency_overrides[main.current_user] = lambda: main.User(username="bob")
    response = client.get(f"/orders/{order['id']}")
    assert response.status_code == 404

    main.app.dependency_overrides[main.current_user] = lambda: main.User(username="alice")
