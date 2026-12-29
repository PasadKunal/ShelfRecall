"""Download recalls and save them in Postgres.

Usage: python -m shelfrecall_fetchers.load [--source cpsc] [--since 2026-01-01 | --days 90]

Safe to run again: a recall that is already stored gets updated. The dates only
limit CPSC and FDA. USDA and NHTSA always send everything.
"""

import argparse
import json
import os
import sys
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path

import httpx
import psycopg

from . import cpsc, fda, feeds, fsis, nhtsa
from .brands import rebuild_brands, rebuild_words
from .recall import Recall

LOCAL_DATABASE = "postgresql://shelfrecall:shelfrecall@127.0.0.1:5432/shelfrecall"
RAW_FOLDER = Path(__file__).resolve().parents[2] / "data" / "raw"

# Food and medicine from older notices have long been used or thrown out. Five
# years is about as long as canned meat keeps.
YEARS_KEPT = 5
SHORT_LIVED = ("fsis", "fda")

SAVE_RECALL = """
    INSERT INTO recalls (source, recall_number, title, description, hazard,
                         remedy, recall_date, url, models, upcs, makers)
    VALUES (%(source)s, %(recall_number)s, %(title)s, %(description)s, %(hazard)s,
            %(remedy)s, %(recall_date)s, %(url)s, %(models)s, %(upcs)s,
            %(makers)s)
    ON CONFLICT (source, recall_number) DO UPDATE SET
        title = EXCLUDED.title,
        description = EXCLUDED.description,
        hazard = EXCLUDED.hazard,
        remedy = EXCLUDED.remedy,
        recall_date = EXCLUDED.recall_date,
        url = EXCLUDED.url,
        models = EXCLUDED.models,
        upcs = EXCLUDED.upcs,
        makers = EXCLUDED.makers,
        fetched_at = now()
    RETURNING id
"""

SAVE_PRODUCT = """
    INSERT INTO recalled_products (recall_id, name, product_type)
    VALUES (%s, %s, %s)
    ON CONFLICT (recall_id, name) DO UPDATE SET product_type = EXCLUDED.product_type
"""

REMOVE_OLD_PRODUCTS = """
    DELETE FROM recalled_products WHERE recall_id = %s AND name <> ALL(%s)
"""


def save_recalls(connection: psycopg.Connection, recalls: Iterable[Recall]) -> int:
    """Insert or update recalls. The caller decides when to commit.

    Each step is sent in bulk. Waiting for a hosted database to answer for every
    single recall takes many minutes.
    """
    recalls = list(recalls)
    if not recalls:
        return 0
    with connection.cursor() as cursor:
        cursor.executemany(SAVE_RECALL, [vars(r) for r in recalls], returning=True)
        # One result per recall, in the order they were sent.
        ids = [cursor.fetchone()[0]]
        while cursor.nextset():
            ids.append(cursor.fetchone()[0])
        saved = list(zip(ids, recalls, strict=True))
        cursor.executemany(
            REMOVE_OLD_PRODUCTS,
            [(id_, [product.name for product in recall.products]) for id_, recall in saved],
        )
        cursor.executemany(
            SAVE_PRODUCT,
            [
                (id_, product.name, product.product_type)
                for id_, recall in saved
                for product in recall.products
            ],
        )
    return len(recalls)


def keep_raw(source: str, name: str, body: bytes) -> None:
    folder = RAW_FOLDER / source
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{date.today()}{name}.json").write_bytes(body)


def fetch_cpsc(client: httpx.Client, since: date) -> list[Recall]:
    body = feeds.fetch_cpsc(client, since)
    keep_raw("cpsc", f"_since_{since}", body)
    return [cpsc.parse_recall(raw) for raw in json.loads(body)]


def oldest_kept(today: date) -> date:
    return today - timedelta(days=365 * YEARS_KEPT + 1)


def fetch_fsis(client: httpx.Client, since: date) -> list[Recall]:
    body = feeds.fetch_fsis(client)
    keep_raw("fsis", "", body)
    recalls = [fsis.parse_recall(raw) for raw in json.loads(body) if fsis.is_english(raw)]
    return [recall for recall in recalls if recall.recall_date >= oldest_kept(date.today())]


def fetch_fda(client: httpx.Client, since: date) -> list[Recall]:
    since = max(since, oldest_kept(date.today()))
    rows: list[list[str]] = []
    for body in feeds.fetch_fda_pages(client):
        page, total = fda.read_page(body)
        rows += page
        # The newest come first, so an old row means the rest are older still.
        dates = [recall.recall_date for recall in map(fda.parse_row, page) if recall]
        if not dates or max(dates) < since or len(rows) >= total:
            break
    keep_raw("fda", f"_since_{since}", json.dumps(rows).encode())
    recalls = [recall for recall in map(fda.parse_row, rows) if recall]
    return [recall for recall in recalls if recall.recall_date >= since]


def fetch_nhtsa(client: httpx.Client, since: date) -> list[Recall]:
    """All years, because old car seats still get donated."""
    files = feeds.fetch_nhtsa_files(client)
    rows = [row for zipped in files for row in nhtsa.read_seats(zipped)]
    # The files are mostly about vehicles, so only the car seats are kept.
    keep_raw("nhtsa", "_child_seats", json.dumps(rows).encode())
    return nhtsa.parse_recalls(rows)


SOURCES = {"cpsc": fetch_cpsc, "fsis": fetch_fsis, "fda": fetch_fda, "nhtsa": fetch_nhtsa}


def remove_expired(connection: psycopg.Connection, today: date) -> None:
    connection.execute(
        "DELETE FROM recalls WHERE source = ANY(%s) AND recall_date < %s",
        (list(SHORT_LIVED), oldest_kept(today)),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=SOURCES, help="only this one")
    period = parser.add_mutually_exclusive_group()
    period.add_argument("--since", type=date.fromisoformat, default=date(1970, 1, 1))
    period.add_argument("--days", type=int, help="only recalls from this many days")
    args = parser.parse_args()
    since = date.today() - timedelta(days=args.days) if args.days else args.since

    fetched: dict[str, list[Recall]] = {}
    failed = []
    with feeds.make_client() as client:
        for source in [args.source] if args.source else SOURCES:
            # One agency's trouble shouldn't hold back the others. Its stored
            # recalls stay, and the site keeps showing when they were updated.
            try:
                fetched[source] = SOURCES[source](client, since)
                if not fetched[source]:
                    raise ValueError("no recalls in the answer")
            except Exception as error:  # A changed feed can fail in any way.
                fetched.pop(source, None)
                failed.append(source)
                print(f"{source} failed: {error!r}", file=sys.stderr)

    # Leaving this block commits. An error inside it saves nothing.
    with psycopg.connect(os.environ.get("DATABASE_URL") or LOCAL_DATABASE) as connection:
        for source, recalls in fetched.items():
            print(f"Saved {save_recalls(connection, recalls)} {source} recalls")
        remove_expired(connection, date.today())
        rebuild_brands(connection)
        rebuild_words(connection)
    if failed:
        raise SystemExit(f"Not updated: {', '.join(failed)}")


if __name__ == "__main__":
    main()
