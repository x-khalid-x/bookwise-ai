"""Protections of the public deployment (BOOKWISE_ENV=production)."""

import importlib

import pytest
from fastapi.testclient import TestClient

from backend.app import main


@pytest.fixture()
def public(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>app</body></html>")
    (dist / "assets" / "app-abc123.js").write_text("console.log(1)")
    monkeypatch.setenv("BOOKWISE_ENV", "production")
    monkeypatch.setenv("PROFILE_STORAGE", "browser")
    monkeypatch.setenv("BOOKWISE_STATIC_DIR", str(dist))
    monkeypatch.setenv("BOOKWISE_WARMUP", "0")

    def build(**extra):
        for key, value in extra.items():
            monkeypatch.setenv(key, value)
        app = importlib.reload(main).app
        return TestClient(app, raise_server_exceptions=False)

    yield build
    for key in ("BOOKWISE_ENV", "PROFILE_STORAGE", "BOOKWISE_STATIC_DIR",
                "RATE_LIMIT_PER_MIN", "RATE_LIMIT_EXPENSIVE_PER_MIN",
                "TRUST_PROXY"):
        monkeypatch.delenv(key, raising=False)
    importlib.reload(main)


def test_api_documentation_is_not_exposed(public):
    client = public()
    for path in ("/docs", "/redoc", "/openapi.json", "/dev/demo"):
        response = client.get(path)
        # never the interactive docs or the schema
        assert "swagger" not in response.text.lower()
        assert "openapi" not in response.text.lower()
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/docs").status_code in (404,)


def test_dataset_users_cannot_be_queried(public):
    client = public()
    assert client.get("/api/recommendations/99").status_code == 404
    assert client.get("/api/recommendations/1", params={"top_k": 5}).status_code == 404
    # the reader-facing recommendation features remain available
    assert client.get("/api/recommendations/popular").status_code == 200
    assert client.post("/api/recommendations/for-profile", json={}).status_code == 200


def test_server_side_profile_writes_are_closed(public):
    client = public()
    assert client.post("/api/profiles", json={}).status_code == 404
    assert client.put("/api/profiles/" + "0" * 32 + "/favorites/0439136350"
                      ).status_code == 404


def test_security_headers_and_caching(public):
    client = public()
    page = client.get("/books/123")
    assert page.headers["x-content-type-options"] == "nosniff"
    assert page.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    assert "script-src 'self'" in page.headers["content-security-policy"]
    assert page.headers["cache-control"] == "no-cache"
    asset = client.get("/assets/app-abc123.js")
    assert "immutable" in asset.headers["cache-control"]
    assert client.get("/health").status_code == 200


def test_rate_limit_returns_429_and_spares_static_files_and_health(public):
    client = public(RATE_LIMIT_PER_MIN="5")
    codes = [client.get("/api/books", params={"page_size": 1}).status_code
             for _ in range(8)]
    assert codes[:5] == [200] * 5 and set(codes[5:]) == {429}
    limited = client.get("/api/books", params={"page_size": 1})
    assert int(limited.headers["retry-after"]) >= 1
    assert limited.json() == {"detail": "Too many requests"}
    assert client.get("/").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/assets/app-abc123.js").status_code == 200


def test_expensive_routes_have_a_stricter_budget(public):
    client = public(RATE_LIMIT_PER_MIN="40", RATE_LIMIT_EXPENSIVE_PER_MIN="3")
    codes = [client.post("/api/recommendations/for-profile", json={}).status_code
             for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    assert client.get("/api/books", params={"page_size": 1}).status_code == 200


def test_rate_limit_is_per_client_and_cannot_be_spoofed_behind_the_proxy(public):
    client = public(RATE_LIMIT_PER_MIN="3", TRUST_PROXY="1")

    def call(forwarded):
        return client.get("/api/books", params={"page_size": 1},
                          headers={"X-Forwarded-For": forwarded}).status_code

    # a visitor forging the left-most entry shares the budget of the address
    # the proxy appended (right-most)
    assert [call(f"{i}.1.1.1, 9.9.9.9") for i in range(3)] == [200, 200, 200]
    assert call("77.7.7.7, 9.9.9.9") == 429
    assert call("77.7.7.7, 8.8.8.8") == 200  # another real client


def test_file_and_secret_paths_are_never_served(public, tmp_path):
    (tmp_path / "books.db").write_text("secret")
    client = public()
    for path in ("/books.db", "/backend/data/books.db", "/../books.db",
                 "/%2e%2e/books.db", "/models/m3_engine_compact/m3_loader.py",
                 "/.env", "/backend/app/main.py"):
        response = client.get(path)
        assert "secret" not in response.text
        assert "def " not in response.text and "import " not in response.text
        assert response.text.strip() == "<html><body>app</body></html>" or \
            response.status_code == 404


def test_startup_fails_clearly_when_data_is_missing(public, monkeypatch, tmp_path):
    from backend.app.services import catalog_service
    monkeypatch.setattr(catalog_service, "DATABASE_PATH", tmp_path / "missing.db")
    client = public()
    with pytest.raises(RuntimeError, match="Required data files are missing"):
        with client:  # runs the lifespan
            pass


def test_missing_static_files_are_404_but_app_routes_work(public):
    client = public()
    assert client.get("/assets/nope.js").status_code == 404
    assert client.get("/robots-missing.txt").status_code == 404
    assert client.get("/assets/app-abc123.js").status_code == 200
    for route in ("/", "/library", "/books/0439136350", "/for-you"):
        response = client.get(route)
        assert response.status_code == 200
        assert "app" in response.text


def test_oversized_request_bodies_are_refused(public):
    client = public()
    big = b"{" + b" " * 300_000 + b"}"
    response = client.post("/api/recommendations/for-profile", content=big,
                           headers={"content-type": "application/json"})
    assert response.status_code == 413
    assert client.post("/api/recommendations/for-profile",
                       json={"favorites": ["0439136350"]}).status_code == 200


def test_overlong_path_is_404_not_500(public):
    client = public()
    assert client.get("/" + "a" * 5000).status_code in (200, 404)  # never 500
