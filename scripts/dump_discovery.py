"""Dump deterministic outputs of the discovery features (for comparing two
engine directories). Usage: M3_ENGINE_DIR=... python -m scripts.dump_discovery out.json"""

import json
import random
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import discovery_service as ds  # noqa: E402
from backend.app.services.recommendation_service import get_recommendations  # noqa: E402


def main(out):
    rng = random.Random(7)
    con = sqlite3.connect(f"file:{ROOT / 'backend/data/books.db'}?mode=ro", uri=True)
    isbns = [r[0] for r in con.execute("SELECT isbn FROM books")]
    result = {"similar": {}, "content": [], "popular": None, "m3": {}}
    for isbn in rng.sample(isbns, 150):
        s = ds.similar_books(isbn, 10)
        result["similar"][isbn] = None if s is None else [
            (i["isbn"], i["score"], i["explanation"]["text"]) for i in s["items"]]
    for _ in range(60):
        favs = rng.sample(isbns, rng.randint(1, 3))
        rated = {i: rng.randint(1, 5) for i in rng.sample(isbns, rng.randint(0, 3))}
        r = ds.content_recommendations(favs, rated, [], [], 12)
        result["content"].append({
            "favs": favs, "rated": rated, "seeds": r["seeds"],
            "items": [(i["isbn"], i["score"], i["explanation"]["text"]) for i in r["items"]]})
    p = ds.popular(30)
    result["popular"] = [(i["isbn"], i["explanation"]["text"]) for i in p["items"]]
    users = sorted(ds._deps().m3_m1_user_to_idx)
    for user in rng.sample(users, 60):
        recs = get_recommendations(user, 15)["items"]
        result["m3"][str(user)] = [
            (i["isbn"], i["title"], i["score"], i["source"], i["rank_m1"], i["rank_m2"])
            for i in recs]
    Path(out).write_text(json.dumps(result, sort_keys=True), encoding="utf-8")
    print("written", out, "similar", len(result["similar"]), "content",
          len(result["content"]), "m3", len(result["m3"]))


if __name__ == "__main__":
    main(sys.argv[1])
