"""Download CPSC recalls and save them in Postgres.

Usage: python -m shelfrecall_fetchers.load [--since 2026-01-01 | --days 90]

Safe to run again: a recall that is already stored gets updated.
"""

import argparse
import json
import os
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path

import psycopg

from . import feeds
from .brands import rebuild_brands, rebuild_words
from .cpsc import Recall, parse_recall

LOCAL_DATABASE = "postgresql://shelfrecall:shelfrecall@127.0.0.1:5432/shelfrecall"
RAW_FOLDER = Path(__file__).resolve().parents[2] / "data" / "raw" / "cpsc"

SAVE_RECALL = """
    INSERT INTO recalls (source, recall_number, title, description, hazard,
                         remedy, recall_date, url, models, upcs)
    VALUES (%(source)s, %(recall_number)s, %(title)s, %(description)s, %(hazard)s,
            %(remedy)s, %(recall_date)s, %(url)s, %(models)s, %(upcs)s)
    ON CONFLICT (source, recall_number) DO UPDATE SET
        title = EXCLUDED.title,
        description = EXCLUDED.description,
        hazard = EXCLUDED.hazard,
        remedy = EXCLUDED.remedy,
        recall_date = EXCLUDED.recall_date,
        url = EXCLUDED.url,
        models = EXCLUDED.models,
        upcs = EXCLUDED.upcs,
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    period = parser.add_mutually_exclusive_group()
    period.add_argument("--since", type=date.fromisoformat, default=date(1970, 1, 1))
    period.add_argument("--days", type=int, help="only recalls from this many days")
    args = parser.parse_args()
    since = date.today() - timedelta(days=args.days) if args.days else args.since

    with feeds.make_client() as client:
        body = feeds.fetch_cpsc(client, since)
    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    raw_file = RAW_FOLDER / f"{date.today()}_since_{since}.json"
    raw_file.write_bytes(body)

    recalls = [parse_recall(raw) for raw in json.loads(body)]
    if not recalls:
        raise SystemExit("CPSC returned no recalls, so nothing was changed.")
    # Leaving this block commits. An error inside it saves nothing.
    with psycopg.connect(os.environ.get("DATABASE_URL") or LOCAL_DATABASE) as connection:
        count = save_recalls(connection, recalls)
        rebuild_brands(connection)
        rebuild_words(connection)
    print(f"Saved {count} CPSC recalls")


if __name__ == "__main__":
    main()
