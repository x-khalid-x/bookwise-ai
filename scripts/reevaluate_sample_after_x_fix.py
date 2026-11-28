"""Re-check only sample rows possibly affected by the lower-case-x fix
(ISBN ending in 'x') plus temporary ERRORs; reuse all other results."""
import collections, csv, sys
from pathlib import Path
import httpx
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_cover_sample as ev  # noqa: E402
from backend.app.services import cover_service  # noqa: E402

D = ROOT / "results" / "cover_audit"
rows = list(csv.DictReader(open(D / "sample_500_seed42.csv", encoding="utf-8")))
client = httpx.Client(timeout=httpx.Timeout(8.0))
changes = []
for r in rows:
    if not (r["isbn"].endswith("x") or r["open_library"] == "ERROR"):
        continue
    new = ev.audit_one(client, {"isbn": r["isbn"], "title": r["title"]})["open_library"]
    changes.append((r["isbn"], r["open_library"], new))
    r["open_library"] = new
    if new == "AVAILABLE":
        r["alt_status"] = r["alt_source"] = r["alt_url"] = r["matched_title"] = ""
    elif new == "MISSING" and not r["alt_status"]:
        out = cover_service.resolve_cover(r["isbn"], r["title"], client)
        r["alt_status"], r["alt_source"], r["alt_url"] = out["status"], out["source"] or "", out["url"] or ""
with open(D / "sample_500_seed42_after_xfix.csv", "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("rechecked", changes)
print("OL:", dict(collections.Counter(r["open_library"] for r in rows)))
print("ALT:", dict(collections.Counter(f'{r["alt_status"]}:{r["alt_source"]}' for r in rows if r["alt_status"])))
