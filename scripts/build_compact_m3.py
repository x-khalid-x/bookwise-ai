"""Build models/m3_engine_compact/ from models/m3_engine/ (originals are only
read, never modified).

    python -m scripts.build_compact_m3

The output is a derived, loss-free re-encoding: strings of work keys become
integer ids (bijection), histories become CSR arrays. `m3_service.py` and
`m3_functions.py` are copied byte for byte. Equivalence is checked
separately by `scripts/verify_compact_m3.py`.
"""

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "models" / "m3_engine"
DST = ROOT / "models" / "m3_engine_compact"

COPY = [
    "m3_service.py", "m3_functions.py", "m1_tfidf_matrix.npz",
    "m1_user_profiles.npz", "m2_item_user.npz", "m2_item_vectors.npz",
    "m1_idx_to_isbn.npy", "m1_eligible_mask.npy", "m2_book_isbns.npy",
    "m2_book_counts.npy", "m0_ranked_isbns.npy", "m1_user_to_idx.json",
    "m2_user_to_idx.json", "m2_positive_indices.npz",
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(name):
    with open(SRC / name, encoding="utf-8") as f:
        return json.load(f)


def csr_from_sets(mapping, encode=None):
    users = sorted(int(u) for u in mapping)
    offsets, values = [0], []
    for user in users:
        items = mapping[str(user)]
        encoded = sorted(encode(i) for i in items) if encode else sorted(items)
        values.extend(encoded)
        offsets.append(len(values))
    return (np.array(users, dtype=np.int64), np.array(offsets, dtype=np.int64),
            np.array(values, dtype=np.int32))


def same_sets(a, b):
    return a.keys() == b.keys() and all(set(a[k]) == set(b[k]) for k in a)


def main():
    DST.mkdir(exist_ok=True)
    for name in COPY:
        shutil.copy2(SRC / name, DST / name)
    for name in ("m3_service.py", "m3_functions.py"):
        assert sha(SRC / name) == sha(DST / name), name
    shutil.copy2(ROOT / "scripts" / "m3_compact_loader.py", DST / "m3_loader.py")

    # ---- work keys -> integer ids (bijection) ------------------------------
    vocab = {}

    def wid(text):
        value = vocab.get(text)
        if value is None:
            value = vocab[text] = len(vocab)
        return value

    with np.load(SRC / "m1_work_keys_compressed.npz", allow_pickle=False) as a:
        work_keys = a["work_keys"]
    work_ids = np.array([wid(str(w)) for w in work_keys], dtype=np.int32)
    del work_keys
    np.save(DST / "m1_work_ids.npy", work_ids)

    isbn_to_work = load_json("isbn_to_work.json")
    keys = np.array(sorted(isbn_to_work), dtype=str)
    values = np.array([wid(isbn_to_work[k]) for k in keys], dtype=np.int32)
    np.savez_compressed(DST / "isbn_to_work_ids.npz", isbns=keys, work_ids=values)

    m2_isbns = np.load(SRC / "m2_book_isbns.npy", allow_pickle=False)
    order = np.argsort(m2_isbns.astype(str), kind="stable")
    np.savez_compressed(DST / "m2_isbn_to_idx.npz",
                        isbns=m2_isbns.astype(str)[order], idx=order.astype(np.int32))
    assert len(set(m2_isbns.tolist())) == len(m2_isbns)  # keys unique

    # ---- histories -------------------------------------------------------------
    m1_isbns = load_json("m1_user_seen_isbns.json")
    m2_isbns_seen = load_json("m2_user_seen_isbns.json")
    m1_works = load_json("m1_user_seen_works.json")
    m2_works = load_json("m2_user_seen_works.json")
    m1_idx = load_json("m1_user_seen_indices.json")

    isbn_vocab_list = sorted({i for s in m1_isbns.values() for i in s} |
                             {i for s in m2_isbns_seen.values() for i in s})
    isbn_index = {i: n for n, i in enumerate(isbn_vocab_list)}
    np.save(DST / "isbn_vocab.npy", np.array(isbn_vocab_list, dtype=str))

    def save_csr(name, data):
        users, offsets, vals = data
        np.savez_compressed(DST / name, users=users, offsets=offsets, values=vals)

    save_csr("seen_isbns_m1.npz", csr_from_sets(m1_isbns, isbn_index.__getitem__))
    save_csr("seen_works_m1.npz", csr_from_sets(m1_works, wid))
    save_csr("seen_indices_m1.npz", csr_from_sets(m1_idx))
    for flag, a, b, encode, name in (
        ("SHARED_ISBNS", m1_isbns, m2_isbns_seen, isbn_index.__getitem__, "seen_isbns_m2.npz"),
        ("SHARED_WORKS", m1_works, m2_works, wid, "seen_works_m2.npz"),
    ):
        flag_path = DST / flag
        flag_path.unlink(missing_ok=True)
        if same_sets(a, b):
            flag_path.write_text("identical to M1 histories (verified)\n")
        else:
            save_csr(name, csr_from_sets(b, encode))

    np.save(DST / "m1_work_ids.npy", work_ids)  # after wid() saw every string
    print("work vocabulary:", len(vocab), "strings -> int32 ids")
    for flag in ("SHARED_ISBNS", "SHARED_WORKS"):
        print(flag, (DST / flag).exists())
    total = sum(p.stat().st_size for p in DST.iterdir())
    print(f"compact directory: {total / 2**20:.0f} MB on disk")


if __name__ == "__main__":
    main()
