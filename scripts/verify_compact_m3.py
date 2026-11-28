"""Check that the compact M3 engine gives exactly the same recommendations as
the original one, and measure memory.

    python -m scripts.verify_compact_m3 equivalence [--users 1000] [--top-k 30]
    python -m scripts.verify_compact_m3 memory original|compact

Originals are only read. Equality is exact: same ISBN order, same sources,
same ranks, same floating-point scores.
"""

import argparse
import importlib.util
import random
import sys
import time
from pathlib import Path

import pandas as pd
import psutil

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "models" / "m3_engine"
COMPACT = ROOT / "models" / "m3_engine_compact"


def load_service(engine_dir: Path, tag: str):
    spec = importlib.util.spec_from_file_location(
        f"m3_service_{tag}", engine_dir / "m3_service.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.M3RecommendationService(engine_dir=engine_dir)


def rss_mb():
    return psutil.Process().memory_info().rss / 2**20


def equivalence(users: int, top_k: int):
    original = load_service(ORIGINAL, "original")
    compact = load_service(COMPACT, "compact")
    ids = sorted(original.engine.m3_m1_user_to_idx)
    assert ids == sorted(compact.engine.m3_m1_user_to_idx), "user sets differ"
    rng = random.Random(42)
    sample = rng.sample(ids, min(users, len(ids)))
    # edge cases: users without any M1 profile or without M2 positives
    profiles = original.engine.m3_m1_user_profiles
    idx = original.engine.m3_m1_user_to_idx
    no_profile = [u for u in ids if profiles[idx[u]].nnz == 0][:25]
    no_positive = [u for u in ids
                   if len(original.engine.m2_user_positive_indices.get(u, [])) == 0][:25]
    sample = list(dict.fromkeys(sample + no_profile + no_positive))
    print(f"users compared: {len(sample)} (random {users}, "
          f"no-profile {len(no_profile)}, no-positive {len(no_positive)}), top_k={top_k}")
    mismatches, started = [], time.time()
    for n, user in enumerate(sample, 1):
        a = original.recommend(user, top_k)
        b = compact.recommend(user, top_k)
        try:
            pd.testing.assert_frame_equal(a, b, check_exact=True)
        except AssertionError as exc:
            mismatches.append((user, str(exc)[:200]))
        if n % 100 == 0:
            print(f"  {n}/{len(sample)} compared, mismatches so far: "
                  f"{len(mismatches)} ({time.time() - started:.0f}s)")
            sys.stdout.flush()
    print(f"RESULT: {len(sample) - len(mismatches)}/{len(sample)} identical, "
          f"{len(mismatches)} mismatches")
    for m in mismatches[:5]:
        print("  MISMATCH", m)
    return 1 if mismatches else 0


def memory(which: str):
    base = rss_mb()
    start = time.time()
    service = load_service(ORIGINAL if which == "original" else COMPACT, which)
    loaded = time.time() - start
    after_load = rss_mb()
    users = sorted(service.engine.m3_m1_user_to_idx)[:200:10]
    t0 = time.time()
    for user in users:
        service.recommend(user, 12)
    per_call = (time.time() - t0) / len(users)
    detailed = service.recommend(users[0], 10)
    print(f"{which}: base {base:.0f} MB, after load {after_load:.0f} MB "
          f"(load {loaded:.1f}s), after requests+catalogue join {rss_mb():.0f} MB, "
          f"peak {psutil.Process().memory_info().peak_wset / 2**20:.0f} MB, "
          f"{per_call * 1000:.0f} ms/request, rows {len(detailed)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    eq = sub.add_parser("equivalence")
    eq.add_argument("--users", type=int, default=1000)
    eq.add_argument("--top-k", type=int, default=30)
    mem = sub.add_parser("memory")
    mem.add_argument("which", choices=["original", "compact"])
    args = parser.parse_args()
    if args.cmd == "memory":
        memory(args.which)
    else:
        sys.exit(equivalence(args.users, args.top_k))
