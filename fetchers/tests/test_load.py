"""These tests need the local database. Without it they are skipped."""

import json
from contextlib import nullcontext
from dataclasses import replace
from datetime import date, timedelta

import httpx
import pytest

from shelfrecall_fetchers import feeds, load
from shelfrecall_fetchers.load import fetch_fda, remove_expired, save_recalls
from shelfrecall_fetchers.recall import Product, Recall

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


def test_only_old_food_and_medicine_notices_are_removed(connection):
    old = replace(CRIB, recall_date=date(2015, 1, 1))
    food = replace(old, source="fsis", recall_number="TEST-LOAD-OLD")
    recent = replace(food, recall_number="TEST-LOAD-NEW", recall_date=date(2025, 1, 1))
    save_recalls(connection, [old, food, recent])
    remove_expired(connection, date(2026, 12, 27))
    rows = connection.execute(
        "SELECT recall_number FROM recalls WHERE recall_number LIKE 'TEST-LOAD-%' ORDER BY 1"
    ).fetchall()
    assert rows == [("TEST-LOAD-1",), ("TEST-LOAD-NEW",)]


def test_fda_pages_stop_once_they_are_old_enough(monkeypatch, tmp_path):
    def page(days_ago):
        day = (date.today() - timedelta(days=days_ago)).strftime("%m/%d/%Y")
        link = f'<a href="/safety/{days_ago}">Zorbex</a>'
        return json.dumps(
            {"recordsTotal": 99, "data": [[day, link, "Relish", "Food", "Milk", "Zorbex"]]}
        )

    asked = []

    def pages(client):
        for days_ago in (1, 20, 200, 2000):
            asked.append(days_ago)
            yield page(days_ago)

    monkeypatch.setattr(feeds, "fetch_fda_pages", pages)
    monkeypatch.setattr("shelfrecall_fetchers.load.RAW_FOLDER", tmp_path)
    recalls = fetch_fda(None, date.today() - timedelta(days=90))
    assert [recall.recall_number for recall in recalls] == ["1", "20"]
    assert asked == [1, 20, 200]


@pytest.mark.parametrize("error", [httpx.ConnectError("down"), TypeError("a field is null")])
def test_one_broken_feed_does_not_hold_back_the_others(monkeypatch, capsys, error):
    def broken(client, since):
        raise error

    saved = []
    monkeypatch.setattr(load, "SOURCES", {"fda": broken, "cpsc": lambda client, since: ["x"]})
    monkeypatch.setattr(load, "save_recalls", lambda connection, recalls: saved.append(recalls))
    for name in ("remove_expired", "rebuild_brands", "rebuild_words"):
        monkeypatch.setattr(load, name, lambda *args: None)
    monkeypatch.setattr(load.psycopg, "connect", lambda url: nullcontext())
    monkeypatch.setattr("sys.argv", ["load"])
    with pytest.raises(SystemExit, match="Not updated: fda"):
        load.main()
    assert saved == [["x"]]
