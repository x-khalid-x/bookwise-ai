"""Cloud demo mode: stateless profile endpoints, gated server profiles,
single-service static serving."""

import importlib

import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.services import user_service

HARRY = "0439136350"
COOKING = "0060163097"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(user_service, "APP_DB_PATH", tmp_path / "app.db")
    return TestClient(main.app, raise_server_exceptions=False)


def test_tastes_give_content_suggestions_without_storing_anything(client, tmp_path):
    body = {"favorites": [HARRY], "ratings": {COOKING: 5}, "top_k": 10}
    data = client.post("/api/recommendations/for-profile", json=body).json()
    assert data["strategy"] == "content" and data["items"]
    isbns = [i["isbn"] for i in data["items"]]
    assert HARRY not in isbns and COOKING not in isbns
    assert not (tmp_path / "app.db").exists()  # nothing was written


def test_stateless_matches_the_stored_profile_result(client):
    pid = client.post("/api/profiles", json={}).json()["id"]
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    stored = client.get(f"/api/profiles/{pid}/recommendations",
                        params={"top_k": 10}).json()
    sent = client.post("/api/recommendations/for-profile",
                       json={"favorites": [HARRY], "top_k": 10}).json()
    assert [i["isbn"] for i in stored["items"]] == [i["isbn"] for i in sent["items"]]


def test_no_tastes_gives_the_popular_list(client):
    data = client.post("/api/recommendations/for-profile", json={}).json()
    assert data["strategy"] == "popular" and data["note"]


@pytest.mark.parametrize("body", [
    {"favorites": ["x"]},
    {"favorites": ["0439136350"] * 201},
    {"ratings": {HARRY: 9}},
    {"ratings": {HARRY: 0}},
    {"top_k": 0},
    {"top_k": 51},
    {"admin": True},
    {"authors": ["a"] * 11},
])
def test_stateless_validation(client, body):
    assert client.post("/api/recommendations/for-profile",
                       json=body).status_code == 422


def test_lookup_returns_books_in_order_and_skips_unknown(client):
    data = client.post("/api/books/lookup",
                       json={"isbns": [COOKING, "9999999999", HARRY, COOKING]}).json()
    assert [b["isbn"] for b in data] == [COOKING, HARRY]
    assert client.post("/api/books/lookup", json={"isbns": []}).status_code == 422
    assert client.post("/api/books/lookup",
                       json={"isbns": ["1234567890"] * 201}).status_code == 422


def test_server_profiles_are_disabled_in_browser_mode(client, monkeypatch):
    monkeypatch.setenv("PROFILE_STORAGE", "browser")
    assert client.post("/api/profiles", json={}).status_code == 404
    assert client.get("/api/profiles/" + "0" * 32).status_code == 404
    # read-only features and stateless routes keep working
    assert client.get("/api/books", params={"page_size": 1}).status_code == 200
    assert client.post("/api/recommendations/for-profile", json={}).status_code == 200
    monkeypatch.setenv("PROFILE_STORAGE", "server")
    assert client.post("/api/profiles", json={}).status_code == 201


def test_single_service_serves_the_frontend_without_shadowing_the_api(
        tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>app</html>")
    (dist / "assets" / "a.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("nope")
    monkeypatch.setenv("BOOKWISE_STATIC_DIR", str(dist))
    reloaded = importlib.reload(main)
    try:
        c = TestClient(reloaded.app, raise_server_exceptions=False)
        assert c.get("/").text == "<html>app</html>"
        assert c.get("/books/123").text == "<html>app</html>"        # SPA route
        assert c.get("/assets/a.js").text == "console.log(1)"
        assert c.get("/health").json()["status"] == "ok"
        assert c.get("/api/books", params={"page_size": 1}).status_code == 200
        assert c.get("/api/nope").status_code == 404
        response = c.get("/../secret.txt")                              # no traversal
        assert response.status_code == 404 and "secret" not in response.text
        encoded = c.get("/%2e%2e/secret.txt")
        assert encoded.status_code == 404 and "secret" not in encoded.text
    finally:
        monkeypatch.delenv("BOOKWISE_STATIC_DIR")
        importlib.reload(main)
