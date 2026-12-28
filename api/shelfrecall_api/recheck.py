"""Check every saved list against the latest recalls. Runs after each update.

Usage: python -m shelfrecall_api.recheck

The logs of this job are public. Print totals only, never items or addresses.
"""

import os
import sys
from uuid import UUID

import psycopg

from .accounts import remove_expired
from .check import LOCAL_DATABASE
from .watchlists import check_all, store_results


def recheck_list(connection: psycopg.Connection, list_id: UUID) -> int:
    """Check one list and return how many new matches were found."""
    # The slow part. The list isn't locked, so its owner can still edit it.
    with connection.transaction():
        (started,) = connection.execute("SELECT now()").fetchone()
        items = connection.execute(
            "SELECT id, text FROM watch_items WHERE watchlist_id = %s", (list_id,)
        ).fetchall()
        results = check_all(connection, items)
    with connection.transaction():
        new = store_results(connection, list_id, results, seen=False)
        connection.execute(
            "UPDATE watchlists SET checked_at = %s WHERE id = %s", (started, list_id)
        )
    return new


def recheck(connection: psycopg.Connection) -> tuple[int, int, int]:
    """Return how many lists were checked, how many failed, and the new matches."""
    # Without this, a failed load would look as if every match had gone away.
    if not connection.execute("SELECT EXISTS (SELECT FROM recall_words)").fetchone()[0]:
        raise SystemExit("Recall data has not been loaded.")
    # Longest wait first, so that running out of time can't skip the same list daily.
    lists = connection.execute("SELECT id FROM watchlists ORDER BY checked_at").fetchall()
    checked = failed = new = 0
    for (list_id,) in lists:
        try:
            new += recheck_list(connection, list_id)
            checked += 1
        except Exception as error:
            # One bad list shouldn't hold back the rest. Only the type is printed,
            # because the message can quote an item.
            print(f"A list failed: {type(error).__name__}", file=sys.stderr)
            failed += 1
    return checked, failed, new


def main() -> None:
    url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE
    # Autocommit, so each list is saved on its own.
    with psycopg.connect(url, autocommit=True) as connection:
        checked, failed, new = recheck(connection)
        remove_expired(connection)
    print(f"Checked {checked} saved lists and found {new} new matches")
    if failed:
        raise SystemExit(f"Not checked: {failed} lists")


if __name__ == "__main__":
    main()
