"""Local latency benchmark of the BookWise API (127.0.0.1 only).

Measures sequential latency and behaviour under limited concurrency.
No external service is called. A dedicated temporary profile is created and
deleted at the end.

    python -m scripts.benchmark_local [--base http://127.0.0.1:8000]
"""

import argparse
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

HARRY = "0439136350"


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def timed(client, path):
    started = time.perf_counter()
    response = client.get(path)
    return (time.perf_counter() - started) * 1000, response.status_code


def sequential(client, path, runs=30, warmup=3):
    for _ in range(warmup):
        client.get(path)
    samples = [timed(client, path) for _ in range(runs)]
    ms = [s[0] for s in samples]
    errors = sum(1 for s in samples if s[1] != 200)
    return {"runs": runs, "median": statistics.median(ms), "p95": pct(ms, .95),
            "max": max(ms), "errors": errors}


def concurrent(base, path, workers, total):
    def one(_):
        with httpx.Client(base_url=base, timeout=60) as c:
            return timed(c, path)

    started = time.perf_counter()
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(one, range(total)))
    wall = time.perf_counter() - started
    ms = [r[0] for r in results]
    return {"workers": workers, "requests": total,
            "throughput_rps": total / wall, "median": statistics.median(ms),
            "p95": pct(ms, .95), "errors": sum(1 for r in results if r[1] != 200)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    assert args.base.startswith(("http://127.0.0.1", "http://localhost")), \
        "local services only"

    with httpx.Client(base_url=args.base, timeout=60) as client:
        profile = client.post("/api/profiles", json={}).json()["id"]
        client.put(f"/api/profiles/{profile}/favorites/{HARRY}")
        client.patch(f"/api/profiles/{profile}", json={"m3_user_id": 99})
        paths = {
            "catalogue page 1": "/api/books?page=1&page_size=12",
            "catalogue page 5000": "/api/books?page=5000&page_size=12",
            "search 'harry potter'": "/api/books?q=harry%20potter&page_size=12",
            "search sorted + author": "/api/books?q=king&sort=title&author=stephen",
            "book details": f"/api/books/{HARRY}",
            "similar books": f"/api/books/{HARRY}/similar?top_k=8",
            "popular": "/api/recommendations/popular?top_k=12",
            "M3 user 99": "/api/recommendations/99?top_k=12",
            "profile (M3 linked)": f"/api/profiles/{profile}/recommendations?top_k=12",
        }
        print("| Endpoint | médiane (ms) | p95 (ms) | max (ms) | erreurs |")
        print("|---|---|---|---|---|")
        for label, path in paths.items():
            r = sequential(client, path)
            print(f"| {label} | {r['median']:.0f} | {r['p95']:.0f} | "
                  f"{r['max']:.0f} | {r['errors']} |")

        client.patch(f"/api/profiles/{profile}", json={"m3_user_id": None})
        r = sequential(client, f"/api/profiles/{profile}/recommendations?top_k=12")
        print(f"| profile (content) | {r['median']:.0f} | {r['p95']:.0f} | "
              f"{r['max']:.0f} | {r['errors']} |")

        print("\n| Endpoint | requêtes simultanées | requêtes | débit (req/s) | médiane (ms) | p95 (ms) | erreurs |")
        print("|---|---|---|---|---|---|---|")
        for label, path, total in (
            ("catalogue", paths["catalogue page 1"], 200),
            ("search", paths["search 'harry potter'"], 200),
            ("M3 user 99", paths["M3 user 99"], 40),
        ):
            for workers in (1, 5, 10):
                r = concurrent(args.base, path, workers, total)
                print(f"| {label} | {workers} | {total} | {r['throughput_rps']:.1f} | "
                      f"{r['median']:.0f} | {r['p95']:.0f} | {r['errors']} |")

        client.delete(f"/api/profiles/{profile}")


if __name__ == "__main__":
    main()
