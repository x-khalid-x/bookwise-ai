"""ISBN validation and conversion helpers."""

import re


def normalize_isbn(value: str | None) -> str | None:
    """Return a clean ISBN-10/13 string or None when invalid."""
    if not value:
        return None
    cleaned = re.sub(r"[\s-]", "", value).upper()
    if re.fullmatch(r"\d{9}[\dX]", cleaned):
        total = sum(
            (10 if c == "X" else int(c)) * (10 - i)
            for i, c in enumerate(cleaned)
        )
        return cleaned if total % 11 == 0 else None
    if re.fullmatch(r"\d{13}", cleaned):
        total = sum(
            int(c) * (1 if i % 2 == 0 else 3)
            for i, c in enumerate(cleaned)
        )
        return cleaned if total % 10 == 0 else None
    return None


def isbn10_to_13(isbn10: str) -> str:
    core = "978" + isbn10[:9]
    total = sum(
        int(c) * (1 if i % 2 == 0 else 3)
        for i, c in enumerate(core)
    )
    return core + str((10 - total % 10) % 10)


def isbn13_to_10(isbn13: str) -> str | None:
    if not isbn13.startswith("978"):
        return None
    core = isbn13[3:12]
    total = sum(int(c) * (10 - i) for i, c in enumerate(core))
    check = (11 - total % 11) % 11
    return core + ("X" if check == 10 else str(check))


def isbn_variants(isbn: str) -> set[str]:
    """All equivalent ISBN forms (10 and 13)."""
    if len(isbn) == 10:
        return {isbn, isbn10_to_13(isbn)}
    other = isbn13_to_10(isbn)
    return {isbn} | ({other} if other else set())


def open_library_cover_url(raw_isbn: str, size: str = "L") -> str | None:
    """Open Library cover URL built from the canonical (upper-case X) ISBN."""
    isbn = normalize_isbn(raw_isbn)
    if not isbn or size not in {"S", "M", "L"}:
        return None
    return f"https://covers.openlibrary.org/b/isbn/{isbn}-{size}.jpg?default=false"
