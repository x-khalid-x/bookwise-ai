
import argparse
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import (
    parse_qsl,
    urlencode,
    urlparse,
    urlunparse,
)

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]

AUDIT_FILE = (
    ROOT / "results"
    / "cover_audit"
    / "cover_audit_progress.csv"
)

EXPECTED_BOOKS = 122668

REQUIRED_COLUMNS = {
    "isbn",
    "title",
    "cover_url",
    "cover_large_url",
    "standard_http",
    "large_http",
    "standard_status",
    "large_status",
    "final_status",
    "checked_at",
}


def prepare_url(value):
    url = str(value).strip()

    if not url:
        return None

    parsed = urlparse(url)

    if (
        parsed.scheme.lower() not in ("http", "https")
        or parsed.hostname != "covers.openlibrary.org"
        or any(char.isspace() for char in url)
    ):
        return None

    params = [
        (key, val)
        for key, val in parse_qsl(
            parsed.query,
            keep_blank_values=True,
        )
        if key.lower() != "default"
    ]

    params.append(("default", "false"))

    return urlunparse(
        parsed._replace(
            query=urlencode(params)
        )
    )


def check_image(session, url, timeout):
    prepared = prepare_url(url)

    if prepared is None:
        return "INVALID_URL", ""

    try:
        with session.get(
            prepared,
            timeout=(5, timeout),
            stream=True,
            allow_redirects=True,
        ) as response:

            code = response.status_code

            if code == 404:
                return "MISSING", str(code)

            if code in (429, 503):
                return "RATE_LIMIT", str(code)

            if code != 200:
                return "HTTP_ERROR", str(code)

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if not content_type.startswith("image/"):
                return "INVALID_CONTENT", str(code)

            return "AVAILABLE", str(code)

    except requests.Timeout:
        return "TIMEOUT", ""

    except requests.RequestException:
        return "NETWORK_ERROR", ""


def save_progress(df):
    temporary = AUDIT_FILE.with_suffix(".tmp")

    try:
        df.to_csv(
            temporary,
            index=False,
            encoding="utf-8",
        )

        os.replace(temporary, AUDIT_FILE)

    finally:
        if temporary.exists():
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(
        description="BookWise AI cover audit"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=12.0,
    )

    parser.add_argument(
        "--save-every",
        type=int,
        default=25,
    )

    args = parser.parse_args()

    if (
        args.limit <= 0
        or args.delay < 0.8
        or args.timeout <= 0
        or args.save_every <= 0
    ):
        parser.error(
            "Parametres invalides : "
            "limit > 0, delay >= 0.8, "
            "timeout > 0, save-every > 0"
        )

    if not AUDIT_FILE.is_file():
        raise FileNotFoundError(AUDIT_FILE)

    audit = pd.read_csv(
        AUDIT_FILE,
        dtype=str,
        keep_default_na=False,
    )

    if len(audit) != EXPECTED_BOOKS:
        raise ValueError(
            "Nombre de livres inattendu."
        )

    if not audit["isbn"].is_unique:
        raise ValueError(
            "ISBN dupliques dans le CSV."
        )

    if not REQUIRED_COLUMNS.issubset(
        audit.columns
    ):
        raise ValueError(
            "Colonnes du CSV incompatibles."
        )

    pending = audit[
        audit["final_status"] == "PENDING"
    ]

    batch = pending.head(args.limit)

    print("=" * 65)
    print("BOOKWISE AI — AUDIT AUTONOME")
    print("=" * 65)
    print("Livres en attente :", len(pending))
    print("Lot selectionne :", len(batch))
    print("Pause minimale :", args.delay, "s")
    print("Sauvegarde tous les :", args.save_every)
    print("-" * 65, flush=True)

    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "BookWiseAI-CoverAudit/1.0 "
            "(educational metadata verification)"
        ),
        "Accept": "image/*",
    })

    processed = 0
    rate_limited = False

    try:
        for index, book in batch.iterrows():

            standard_status, standard_http = (
                check_image(
                    session,
                    book["cover_url"],
                    args.timeout,
                )
            )

            large_status = "NOT_TESTED"
            large_http = ""

            if standard_status not in (
                "AVAILABLE",
                "RATE_LIMIT",
            ):
                time.sleep(args.delay)

                large_status, large_http = (
                    check_image(
                        session,
                        book["cover_large_url"],
                        args.timeout,
                    )
                )

            if (
                standard_status == "AVAILABLE"
                or large_status == "AVAILABLE"
            ):
                final_status = "AVAILABLE"

            elif (
                standard_status in (
                    "MISSING",
                    "INVALID_URL",
                )
                and large_status in (
                    "MISSING",
                    "INVALID_URL",
                )
            ):
                final_status = "MISSING"

            else:
                final_status = "UNCERTAIN"

            audit.at[index, "standard_http"] = (
                standard_http
            )
            audit.at[index, "large_http"] = (
                large_http
            )
            audit.at[index, "standard_status"] = (
                standard_status
            )
            audit.at[index, "large_status"] = (
                large_status
            )
            audit.at[index, "final_status"] = (
                final_status
            )
            audit.at[index, "checked_at"] = (
                datetime.now(timezone.utc)
                .isoformat()
            )

            processed += 1

            print(
                f"{processed:05d}/{len(batch)} "
                f"{book['isbn']} "
                f"{final_status}",
                flush=True,
            )

            if processed % args.save_every == 0:
                save_progress(audit)

                print(
                    "[SAUVEGARDE]",
                    processed,
                    "livres",
                    flush=True,
                )

            if (
                standard_status == "RATE_LIMIT"
                or large_status == "RATE_LIMIT"
            ):
                rate_limited = True

                print(
                    "Limitation serveur detectee. "
                    "Arret de l'audit.",
                    flush=True,
                )
                break

            time.sleep(
                args.delay
                + random.uniform(0, 0.3)
            )

    finally:
        session.close()

        if processed:
            save_progress(audit)

    print("\nRESULTATS")
    print("-" * 65)

    print(
        audit["final_status"]
        .value_counts()
        .to_string()
    )

    print("\nLivres traites :", processed)
    print("Limitation serveur :", rate_limited)
    print("Base SQLite : INCHANGEE")


if __name__ == "__main__":
    main()
