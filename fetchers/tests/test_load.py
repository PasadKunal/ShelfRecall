"""These tests need the local database. Without it they are skipped."""

import os
from dataclasses import replace
from datetime import date

import psycopg
import pytest

from shelfrecall_fetchers.cpsc import Product, Recall
from shelfrecall_fetchers.load import LOCAL_DATABASE, save_recalls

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


@pytest.fixture
def connection():
    url = os.environ.get("DATABASE_URL", LOCAL_DATABASE)
    try:
        connection = psycopg.connect(url, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("local database is not running")
    yield connection
    connection.rollback()
    connection.close()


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
