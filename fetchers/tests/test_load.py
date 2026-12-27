"""These tests need the local database. Without it they are skipped."""

from dataclasses import replace
from datetime import date

from shelfrecall_fetchers.cpsc import Product, Recall
from shelfrecall_fetchers.load import save_recalls

CRIB = Recall(
    source="cpsc",
    recall_number="TEST-LOAD-1",
    title="Example Co. Recalls Cribs",
    description="",
    hazard="",
    remedy="",
    recall_date=date(2026, 1, 1),
    url="https://example.com/1",
    models=["CR-100"],
    upcs=[],
    products=[Product("Crib", "Cribs"), Product("Bassinet", "Cribs")],
)


def stored(connection):
    return connection.execute(
        """
        SELECT r.title, r.models, array_agg(p.name ORDER BY p.name)
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        WHERE r.recall_number = 'TEST-LOAD-1' GROUP BY r.id
        """
    ).fetchall()


def test_saving_twice_does_not_duplicate(connection):
    save_recalls(connection, [CRIB])
    save_recalls(connection, [CRIB])
    assert stored(connection) == [
        ("Example Co. Recalls Cribs", ["CR-100"], ["Bassinet", "Crib"])
    ]


def test_changes_in_the_feed_replace_old_values(connection):
    save_recalls(connection, [CRIB])
    save_recalls(
        connection, [replace(CRIB, title="Updated", products=[Product("Crib", "")])]
    )
    assert stored(connection) == [("Updated", ["CR-100"], ["Crib"])]


def test_products_stay_with_their_own_recall(connection):
    other = replace(CRIB, recall_number="TEST-LOAD-2", products=[Product("Heater", "")])
    assert save_recalls(connection, [other, CRIB]) == 2
    assert stored(connection)[0][2] == ["Bassinet", "Crib"]


def test_saving_nothing_is_fine(connection):
    assert save_recalls(connection, []) == 0
