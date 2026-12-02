from fastapi.testclient import TestClient

from app.main import app, current_principal
from app.policy import Principal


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


def test_resource_endpoint_requires_bearer_token():
    response = client.get("/resources/FIN-001")
    assert response.status_code == 401


class FakeDatabase:
    def __init__(self, row):
        self.row = row
        self.query_params = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return self

    def execute(self, _query, params):
        self.query_params = params

    def fetchone(self):
        return self.row


def test_resource_query_is_department_scoped(monkeypatch):
    database = FakeDatabase(("FIN-001", "Finance", "internal", "Budget", "Synthetic"))
    monkeypatch.setattr("app.main.psycopg.connect", lambda **_: database)
    for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.setenv(key, "test")
    app.dependency_overrides[current_principal] = lambda: Principal("alice", "Finance", frozenset({"reader"}))
    try:
        response = client.get("/resources/FIN-001")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert database.query_params == ("FIN-001", "Finance")


def test_confidential_resource_is_denied_to_basic_reader(monkeypatch):
    database = FakeDatabase(("FIN-002", "Finance", "confidential", "Payments", "Synthetic"))
    monkeypatch.setattr("app.main.psycopg.connect", lambda **_: database)
    for key in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.setenv(key, "test")
    app.dependency_overrides[current_principal] = lambda: Principal("alice", "Finance", frozenset({"reader"}))
    try:
        response = client.get("/resources/FIN-002")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 404
    assert "Payments" not in response.text
