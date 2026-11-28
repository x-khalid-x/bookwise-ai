"""Health, CORS, error handling."""

from fastapi.testclient import TestClient

from backend.app import main
from backend.app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_health():
    data = client.get("/health").json()
    assert data["status"] == "ok" and data["version"] == main.VERSION


def test_cors_allows_only_configured_origins():
    ok = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    other = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_unexpected_errors_do_not_leak_details(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("secret internal path C:/private/file")

    monkeypatch.setattr(
        "backend.app.api.routes.books.list_books", boom)
    response = client.get("/api/books")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "secret" not in response.text


def test_unknown_route_is_404_json():
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert "detail" in response.json()


def test_openapi_documents_all_feature_groups():
    paths = client.get("/openapi.json").json()["paths"]
    for expected in (
        "/api/books", "/api/books/{isbn}/similar",
        "/api/recommendations/popular", "/api/recommendations/{user_id}",
        "/api/profiles", "/api/profiles/{profile_id}/recommendations",
        "/api/covers/{isbn}",
    ):
        assert expected in paths
