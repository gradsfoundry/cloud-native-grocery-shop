from fastapi.testclient import TestClient

from main import app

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
