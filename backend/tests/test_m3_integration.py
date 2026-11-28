"""M3 integration: what is real M3, what is a fallback, and whether the
explanations match the calculations. Artifacts are only read."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import discovery_service as ds
from backend.app.services import user_service
from backend.app.services.recommendation_service import get_recommendations

HARRY = "0439136350"        # Harry Potter 3
COOKING = "0060163097"      # 365 Easy Low-Calorie Recipes
USER = 99


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(user_service, "APP_DB_PATH", tmp_path / "app.db")
    return TestClient(app)


@pytest.fixture()
def pid(client):
    return client.post("/api/profiles", json={}).json()["id"]


def recs(client, pid, k=10):
    return client.get(f"/api/profiles/{pid}/recommendations",
                      params={"top_k": k}).json()


def test_linked_profile_returns_exactly_the_m3_output(client, pid):
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": USER})
    data = recs(client, pid)
    direct = get_recommendations(USER, 10)["items"]
    assert data["strategy"] == "m3"
    assert [i["isbn"] for i in data["items"]] == [d["isbn"] for d in direct]


def test_m3_never_returns_books_the_user_already_read(client, pid):
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": USER})
    seen = ds._deps().m3_m1_user_seen_isbns[USER]
    isbns = {i["isbn"] for i in recs(client, pid, 30)["items"]}
    assert isbns and not isbns & seen


def test_three_strategies_are_distinct_and_labelled(client, pid):
    assert recs(client, pid)["strategy"] == "popular"
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    assert recs(client, pid)["strategy"] == "content"
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": USER})
    assert recs(client, pid)["strategy"] == "m3"
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": None})
    assert recs(client, pid)["strategy"] == "content"


def test_interactions_change_content_suggestions(client, pid):
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    wizard = [i["isbn"] for i in recs(client, pid)["items"]]
    other = client.post("/api/profiles", json={}).json()["id"]
    client.put(f"/api/profiles/{other}/favorites/{COOKING}")
    kitchen = [i["isbn"] for i in recs(client, other)["items"]]
    assert wizard != kitchen
    assert len(set(wizard) & set(kitchen)) <= 2


def test_good_rating_influences_but_bad_rating_does_not(client, pid):
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    base = [i["isbn"] for i in recs(client, pid, 50)["items"]]
    client.put(f"/api/profiles/{pid}/ratings/{COOKING}", json={"rating": 1})
    assert [i["isbn"] for i in recs(client, pid, 50)["items"]] == base
    client.put(f"/api/profiles/{pid}/ratings/{COOKING}", json={"rating": 5})
    changed = [i["isbn"] for i in recs(client, pid, 50)["items"]]
    assert changed != base


def test_preferences_alone_drive_suggestions(client, pid):
    client.put(f"/api/profiles/{pid}/preferences",
               json={"authors": ["Stephen King"], "keywords": []})
    data = recs(client, pid)
    assert data["strategy"] == "content" and data["items"]
    assert any("Stephen King" in i["explanation"]["text"]
               for i in data["items"])


def test_linked_profile_ignores_new_interactions_documented_limit(client, pid):
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": USER})
    before = [i["isbn"] for i in recs(client, pid)["items"]]
    client.put(f"/api/profiles/{pid}/favorites/{COOKING}")
    after = [i["isbn"] for i in recs(client, pid)["items"]]
    # M3 is frozen on its training history: favorites do not change it.
    assert before == after


def test_content_explanation_matches_the_calculation(client, pid):
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    items = recs(client, pid)["items"]
    matrix = ds._deps().m3_m1_balanced_matrix
    for item in items:
        d = item["explanation"]["details"]
        assert d["closest_seed_isbn"] == HARRY
        a, b = ds.row_of(HARRY), ds.row_of(item["isbn"])
        cosine = float((matrix[a] @ matrix[b].T).toarray()[0, 0])
        assert d["cosine_to_seed"] == pytest.approx(cosine, abs=1e-3)
        assert "favoris" in item["explanation"]["text"]


def test_m3_explanation_matches_engine_source(client, pid):
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": USER})
    for item in recs(client, pid, 20)["items"]:
        d = item["explanation"]["details"]
        source = d["source"]
        assert (d["rank_m1"] is not None) == ("M1" in source)
        assert (d["rank_m2"] is not None) == ("M2" in source)
        text = item["explanation"]["text"]
        if source == "M1+M2":
            assert "lecteurs aux goûts proches" in text
        elif source == "M1":
            assert "même univers" in text
        elif source == "M2":
            assert "goûts similaires" in text
        else:
            assert text == "Populaire auprès des lecteurs."


def test_popular_explanation_rank_matches_the_ranking(client):
    data = client.get("/api/recommendations/popular",
                      params={"top_k": 5, "offset": 10}).json()
    ranking = ds._deps().m3_m1_m0_ranked_isbns
    for position, item in enumerate(data["items"], start=11):
        assert item["isbn"] == ranking[position - 1]
        assert item["explanation"]["details"]["rank_m0"] == position

