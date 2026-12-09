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
