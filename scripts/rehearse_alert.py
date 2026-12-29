"""Practise an alert from start to end with a made-up recall.

Usage: python scripts/rehearse_alert.py someone@example.com

It saves a list, adds the recall the way the daily job does, checks the list again and
sends whatever is waiting. It refuses to run where anyone has an account, so it can't
touch the real site. Use a copy of the database, or a new one with some recalls loaded.
"""

import os
import sys
from datetime import date

import psycopg
from shelfrecall_api import alerts, recheck
from shelfrecall_api.watchlists import create_list
from shelfrecall_fetchers.brands import rebuild_brands, rebuild_words
from shelfrecall_fetchers.load import save_recalls
from shelfrecall_fetchers.recall import Product, Recall

# The title says so too, because it is what the email shows.
PRACTICE = Recall(
    source="cpsc",
    recall_number="PRACTICE-1",
    title="PRACTICE ONLY, not a real recall: Zorbex Recalls Wooden Cribs",
    description="Made up to test alert emails. Model ZX-1005.",
    hazard="None. This is made up.",
    remedy="None. This is made up.",
    recall_date=date.today(),
    url="https://www.cpsc.gov/Recalls",
    models=["ZX-1005"],
    upcs=[],
    makers=["Zorbex"],
    products=[Product("Zorbex Wooden Cribs", "Cribs")],
)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    # No default, so the database is always chosen on purpose.
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        if connection.execute("SELECT EXISTS (SELECT FROM users)").fetchone()[0]:
            raise SystemExit("This database has accounts in it, so nothing was changed.")
        (user_id,) = connection.execute(
            "INSERT INTO users (email) VALUES (%s) RETURNING id", (sys.argv[1],)
        ).fetchone()
        items = ["zorbex crib ZX-1005", "starbucks apron"]
        create_list(connection, user_id, "Practice list", items, alerts=True)
    # Before the recall exists, there must be nothing to report.
    recheck.main()
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        save_recalls(connection, [PRACTICE])
        rebuild_brands(connection)
        rebuild_words(connection)
    recheck.main()
    alerts.main()
    # A second run must not send it again.
    recheck.main()
    alerts.main()


if __name__ == "__main__":
    main()
