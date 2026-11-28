"""Memory-compact loader for the M3 engine (drop-in `m3_loader.py`).

It is copied next to `m3_service.py` and `m3_functions.py` (byte-identical to
the originals) in `models/m3_engine_compact/` by `scripts/build_compact_m3.py`.
It returns the same 22 dependencies, but:

* work keys are integer ids (a bijection of the original strings, so every
  equality / membership test gives the same answer) instead of a 285 MB
  fixed-width unicode array;
* per-user histories are CSR arrays turned into sets on access;
* ISBN -> value lookups use sorted arrays instead of large dicts;
* history tables identical in M1 and M2 are loaded once and shared.

The trained matrices, rankings and numeric code are untouched.
"""

import json
from pathlib import Path

import numpy as np
from scipy import sparse


class CsrSetMap:
    """user_id -> set, built lazily from CSR arrays (KeyError like a dict)."""

    def __init__(self, user_ids, offsets, values, vocab=None):
        self._row = {int(u): i for i, u in enumerate(user_ids)}
        self._offsets = offsets
        self._values = values
        self._vocab = vocab

    def __getitem__(self, user_id):
        i = self._row[user_id]
        chunk = self._values[self._offsets[i]:self._offsets[i + 1]]
        if self._vocab is not None:
            return set(self._vocab[chunk].tolist())
        return set(chunk.tolist())

    def __contains__(self, user_id):
        return user_id in self._row

    def get(self, user_id, default=None):
        return self[user_id] if user_id in self._row else default

    def __len__(self):
        return len(self._row)

    def __iter__(self):
        return iter(self._row)


class SortedMap:
    """str -> int mapping over a sorted key array (KeyError like a dict)."""

    def __init__(self, keys, values):
        self._keys = keys
        self._values = values

    def __getitem__(self, key):
        key = str(key)
        i = int(np.searchsorted(self._keys, key))
        if i < len(self._keys) and self._keys[i] == key:
            return int(self._values[i])
        raise KeyError(key)

    def __contains__(self, key):
        try:
            self[key]
            return True
        except KeyError:
            return False

    def __len__(self):
        return len(self._keys)


def load_m3_dependencies(engine_dir=None):
    engine_dir = Path(engine_dir) if engine_dir else Path(__file__).resolve().parent
    if not engine_dir.is_dir():
        raise FileNotFoundError(engine_dir)

    def user_mapping(name):
        with open(engine_dir / name, "r", encoding="utf-8") as f:
            return {int(u): int(i) for u, i in json.load(f).items()}

    def csr(name, vocab_name=None):
        with np.load(engine_dir / name, allow_pickle=False) as a:
            users, offsets, values = a["users"], a["offsets"], a["values"]
        vocab = None
        if vocab_name:
            vocab = np.load(engine_dir / vocab_name, allow_pickle=False)
        return CsrSetMap(users, offsets, values, vocab)

    m1_matrix = sparse.load_npz(engine_dir / "m1_tfidf_matrix.npz")
    m1_profiles = sparse.load_npz(engine_dir / "m1_user_profiles.npz")
    m2_item_user = sparse.load_npz(engine_dir / "m2_item_user.npz")
    m2_item_vectors = sparse.load_npz(engine_dir / "m2_item_vectors.npz")
    m1_isbns = np.load(engine_dir / "m1_idx_to_isbn.npy", allow_pickle=False)
    work_ids = np.load(engine_dir / "m1_work_ids.npy", allow_pickle=False)
    eligible_mask = np.load(engine_dir / "m1_eligible_mask.npy", allow_pickle=False)
    m2_isbns = np.load(engine_dir / "m2_book_isbns.npy", allow_pickle=False)
    m2_counts = np.load(engine_dir / "m2_book_counts.npy", allow_pickle=False)
    m0_ranking = np.load(engine_dir / "m0_ranked_isbns.npy", allow_pickle=False).tolist()

    with np.load(engine_dir / "isbn_to_work_ids.npz", allow_pickle=False) as a:
        isbn_to_work = SortedMap(a["isbns"], a["work_ids"])
    with np.load(engine_dir / "m2_isbn_to_idx.npz", allow_pickle=False) as a:
        m2_isbn_to_idx = SortedMap(a["isbns"], a["idx"])

    m1_seen_isbns = csr("seen_isbns_m1.npz", "isbn_vocab.npy")
    m1_seen_works = csr("seen_works_m1.npz")
    m1_seen_indices = csr("seen_indices_m1.npz")
    # M2 histories identical to M1 are stored once and shared.
    m2_seen_isbns = (m1_seen_isbns if (engine_dir / "SHARED_ISBNS").exists()
                     else csr("seen_isbns_m2.npz", "isbn_vocab.npy"))
    m2_seen_works = (m1_seen_works if (engine_dir / "SHARED_WORKS").exists()
                     else csr("seen_works_m2.npz"))

    with np.load(engine_dir / "m2_positive_indices.npz", allow_pickle=False) as a:
        user_ids, offsets, indices = a["user_ids"], a["offsets"], a["indices"]
    positive_indices = {}
    for i, user_id in enumerate(user_ids):
        positive_indices[int(user_id)] = indices[int(offsets[i]):int(offsets[i + 1])].copy()

    train_isbns = set(m1_isbns[eligible_mask].tolist())

    dependencies = {
        "m3_m1_balanced_matrix": m1_matrix,
        "m3_m1_user_profiles": m1_profiles,
        "m3_m1_idx_to_isbn": m1_isbns,
        "m3_m1_work_keys_array": work_ids,
        "m3_common_eligible_mask": eligible_mask,
        "m3_common_train_isbns": train_isbns,
        "m3_m1_m0_ranked_isbns": m0_ranking,
        "m3_m1_user_to_idx": user_mapping("m1_user_to_idx.json"),
        "m3_m1_user_seen_isbns": m1_seen_isbns,
        "m3_m1_user_seen_works": m1_seen_works,
        "m3_m1_user_seen_indices": m1_seen_indices,
        "m3_m1_isbn_to_work": isbn_to_work,
        "m2_item_user": m2_item_user,
        "m2_item_vectors": m2_item_vectors,
        "m2_book_isbns": m2_isbns,
        "m2_book_counts": m2_counts,
        "m2_user_to_idx": user_mapping("m2_user_to_idx.json"),
        "m2_user_seen_isbns": m2_seen_isbns,
        "m2_user_seen_works": m2_seen_works,
        "m2_user_positive_indices": positive_indices,
        "m2_isbn_to_work": isbn_to_work,
        "m2_isbn_to_idx": m2_isbn_to_idx,
    }
    assert m1_matrix.shape[0] == len(m1_isbns)
    assert m1_profiles.shape[0] == len(dependencies["m3_m1_user_to_idx"])
    assert len(work_ids) == len(m1_isbns) == len(eligible_mask)
    assert len(train_isbns) == len(m2_isbns)
    return dependencies
