from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_is_available_without_database():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_fails_closed_without_database(monkeypatch):
    for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not configured"


def test_no_resource_endpoint_is_exposed():
    response = client.get("/resources/FIN-001")
    assert response.status_code == 404
