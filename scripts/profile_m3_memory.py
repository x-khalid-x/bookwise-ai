"""Memory profile of the M3 artifacts (read-only, local).

Loads every artifact of models/m3_engine one by one, in the same way as
m3_loader.py, and reports the resident-memory increase of each step.

    python -m scripts.profile_m3_memory
"""

import gc
import json
import sys
from pathlib import Path

import numpy as np
import psutil
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "models" / "m3_engine"
proc = psutil.Process()


def rss_mb():
    gc.collect()
    return proc.memory_info().rss / 2**20


def step(label, fn, keep):
    before = rss_mb()
    keep[label] = fn()
    after = rss_mb()
    print(f"| {label} | {after - before:7.1f} | {after:7.1f} |")
    sys.stdout.flush()


def main():
    keep = {}
    base = rss_mb()
    print(f"Base interpreter + numpy/scipy: {base:.0f} MB\n")
    print("| Artefact | Δ RSS (Mo) | RSS total (Mo) |")
    print("|---|---|---|")

    def jload(name):
        return lambda: json.load(open(ENGINE / name, encoding="utf-8"))

    step("m1_tfidf_matrix.npz", lambda: sparse.load_npz(ENGINE / "m1_tfidf_matrix.npz"), keep)
    step("m1_user_profiles.npz", lambda: sparse.load_npz(ENGINE / "m1_user_profiles.npz"), keep)
    step("m2_item_user.npz", lambda: sparse.load_npz(ENGINE / "m2_item_user.npz"), keep)
    step("m2_item_vectors.npz", lambda: sparse.load_npz(ENGINE / "m2_item_vectors.npz"), keep)
    step("m1_idx_to_isbn.npy", lambda: np.load(ENGINE / "m1_idx_to_isbn.npy"), keep)

    def work_keys():
        with np.load(ENGINE / "m1_work_keys_compressed.npz") as a:
            return a["work_keys"]

    step("m1_work_keys (npz → array)", work_keys, keep)
    step("m1_eligible_mask.npy", lambda: np.load(ENGINE / "m1_eligible_mask.npy"), keep)
    step("m2_book_isbns.npy", lambda: np.load(ENGINE / "m2_book_isbns.npy"), keep)
    step("m2_book_counts.npy", lambda: np.load(ENGINE / "m2_book_counts.npy"), keep)
    step("m0_ranked_isbns.npy → list", lambda: np.load(ENGINE / "m0_ranked_isbns.npy").tolist(), keep)
    step("m1_user_to_idx.json", jload("m1_user_to_idx.json"), keep)
    step("m1_user_seen_isbns.json", jload("m1_user_seen_isbns.json"), keep)
    step("m1_user_seen_works.json", jload("m1_user_seen_works.json"), keep)
    step("m1_user_seen_indices.json", jload("m1_user_seen_indices.json"), keep)
    step("m2_user_seen_isbns.json", jload("m2_user_seen_isbns.json"), keep)
    step("m2_user_seen_works.json", jload("m2_user_seen_works.json"), keep)
    step("isbn_to_work.json", jload("isbn_to_work.json"), keep)

    def positives():
        with np.load(ENGINE / "m2_positive_indices.npz") as a:
            return a["user_ids"], a["offsets"], a["indices"]

    step("m2_positive_indices.npz", positives, keep)

    print(f"\nTotal after all artifacts: {rss_mb():.0f} MB "
          f"(peak working set {proc.memory_info().peak_wset / 2**20:.0f} MB)")
    wk = keep["m1_work_keys (npz → array)"]
    print(f"work_keys dtype {wk.dtype}, {wk.nbytes / 2**20:.0f} MB for {len(wk)} items")
    mat = keep["m1_tfidf_matrix.npz"]
    print(f"tfidf: shape {mat.shape}, nnz {mat.nnz}, dtype {mat.dtype}, "
          f"{(mat.data.nbytes + mat.indices.nbytes + mat.indptr.nbytes) / 2**20:.0f} MB")


if __name__ == "__main__":
    main()
