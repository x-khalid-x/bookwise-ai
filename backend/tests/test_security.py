"""Security checks: injection, isolation, input limits, SSRF guards."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import cover_service, user_service

client = TestClient(app, raise_server_exceptions=False)

INJECTIONS = [
    "'; DROP TABLE books; --",
    "\" OR 1=1 --",
    "harry' UNION SELECT name,sql,1,1,1,1 FROM sqlite_master --",
    "%' ESCAPE '\\",
    "*", "\"", "NEAR(a b)", "title:potter OR author:king",
]


@pytest.fixture()
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(user_service, "APP_DB_PATH", tmp_path / "app.db")


@pytest.mark.parametrize("payload", INJECTIONS)
def test_search_and_filters_are_injection_safe(payload, catalog_min_total):
    for params in ({"q": payload}, {"author": payload},
                   {"q": "potter", "author": payload}):
        response = client.get("/api/books", params=params)
        assert response.status_code == 200, (payload, response.text[:120])
    assert client.get("/api/books").json()["total"] >= catalog_min_total  # table intact


@pytest.mark.parametrize("payload", INJECTIONS[:3])
def test_isbn_path_parameters_are_safe(payload, isolated):
    assert client.get(f"/api/books/{payload}").status_code in (404, 422)
    assert client.get("/api/covers/" + payload).status_code in (404, 422)
    profile = client.post("/api/profiles", json={}).json()["id"]
    assert client.put(f"/api/profiles/{profile}/favorites/{payload}"
                      ).status_code in (404, 422)


def test_oversized_inputs_are_rejected():
    assert client.get("/api/books", params={"q": "a" * 201}).status_code == 422
    assert client.get("/api/books", params={"author": "a" * 101}
                      ).status_code == 422


def test_profiles_are_isolated(isolated):
    a = client.post("/api/profiles", json={}).json()["id"]
    b = client.post("/api/profiles", json={}).json()["id"]
    client.put(f"/api/profiles/{a}/favorites/0439136350")
    client.put(f"/api/profiles/{a}/ratings/0439136350", json={"rating": 5})
    assert client.get(f"/api/profiles/{b}/library").json() == []
    client.delete(f"/api/profiles/{b}/favorites/0439136350")
    assert len(client.get(f"/api/profiles/{a}/library").json()) == 1
    client.delete(f"/api/profiles/{b}")
    assert client.get(f"/api/profiles/{a}").status_code == 200


def test_profile_ids_cannot_be_guessed_or_traversed(isolated):
    for bad in ("../app", "%2e%2e%2fapp", "0" * 31, "g" * 32, "0" * 33,
                "1' OR '1'='1" + "x" * 20):
        assert client.get(f"/api/profiles/{bad}").status_code in (404, 422)
    assert len(client.post("/api/profiles", json={}).json()["id"]) == 32


def test_hostile_text_is_stored_verbatim_and_never_executed(isolated):
    hostile = "<img src=x onerror=alert(1)><script>alert(1)</script>"
    pid = client.post("/api/profiles", json={"display_name": hostile}).json()["id"]
    data = client.get(f"/api/profiles/{pid}").json()
    # JSON API: stored as text, content-type JSON (React escapes on render).
    assert data["display_name"] == hostile[:80]
    response = client.get(f"/api/profiles/{pid}")
    assert response.headers["content-type"].startswith("application/json")


def test_unknown_fields_and_wrong_methods_are_refused(isolated):
    assert client.post("/api/profiles", json={"admin": True}).status_code == 422
    pid = client.post("/api/profiles", json={}).json()["id"]
    assert client.patch(f"/api/profiles/{pid}", json={"id": "x" * 32}
                        ).status_code == 422
    assert client.post("/api/books").status_code == 405
    assert client.delete("/api/books/0439136350").status_code == 405


def test_error_bodies_never_contain_paths_or_sql(isolated):
    for response in (client.get("/api/books/0000"), client.get("/api/profiles/x"),
                     client.get("/api/recommendations/abc")):
        text = response.text.lower()
        for leak in ("traceback", "sqlite", "c:\\", "select ", ".py"):
            assert leak not in text


# ---- cover resolution: SSRF guards -------------------------------------

@pytest.mark.parametrize("url", [
    "https://evil.example/x",
    "https://books.google.com.evil.example/x",
    "https://127.0.0.1/x",
    "https://169.254.169.254/latest/meta-data",
    "file:///C:/Windows/win.ini",
    "https://user@covers.openlibrary.org@evil.example/x",
])
def test_only_allowed_https_image_hosts_are_accepted(url):
    assert cover_service.safe_image_url(url) is None


def test_plain_http_on_an_allowed_host_is_upgraded_to_https():
    assert cover_service.safe_image_url("http://books.google.com/x") ==         "https://books.google.com/x"


def test_allowed_hosts_are_accepted():
    assert cover_service.safe_image_url(
        "https://covers.openlibrary.org/b/id/1-L.jpg")
    assert cover_service.safe_image_url(
        "https://books.google.com/books/content?id=abc")
