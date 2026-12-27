"""Uses made-up recalls inside a transaction that is always rolled back."""

import os

import psycopg
import pytest

from shelfrecall_api.check import LOCAL_DATABASE
from shelfrecall_api.matcher import Answer, check_item

COMMON = "crib cribs wooden high chair chairs heater box of pencils bright home".split()


def add_recall(connection, number, title, product, brands, models=(), upcs=(), text=""):
    recall_id = connection.execute(
        """
        INSERT INTO recalls (source, recall_number, title, description, recall_date,
                             url, models, upcs)
        VALUES ('cpsc', %s, %s, %s, '2026-01-01', 'https://example.com', %s, %s)
        RETURNING id
        """,
        (number, title, text, list(models), list(upcs)),
    ).fetchone()[0]
    connection.execute(
        "INSERT INTO recalled_products (recall_id, name) VALUES (%s, %s)",
        (recall_id, product),
    )
    for brand in brands:
        connection.execute(
            "INSERT INTO recall_brands VALUES (%s, %s)", (recall_id, brand)
        )


@pytest.fixture
def connection():
    url = os.environ.get("DATABASE_URL", LOCAL_DATABASE)
    try:
        connection = psycopg.connect(url, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("local database is not running")
    # Start empty, so real recalls can't affect the tests.
    connection.execute("DELETE FROM recalls")
    connection.execute("DELETE FROM common_words")
    for word in COMMON:
        connection.execute("INSERT INTO common_words VALUES (%s)", (word,))
    add_recall(
        connection,
        "T-1",
        "Zorbex Recalls Cribs",
        "Zorbex Wooden Cribs",
        ["zorbex"],
        models=["ZX-1005"],
        upcs=["012345678905"],
        text="Also sold as QT77B.",
    )
    add_recall(
        connection, "T-2", "Bright Home Recalls Chairs", "High Chairs", ["bright home"], ["255"]
    )
    yield connection
    connection.rollback()
    connection.close()


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        ("toy 0 12345 67890 5", Answer.LIKELY),
        ("zorbex crib zx1005", Answer.LIKELY),
        ("zorbex crib ZX 1005", Answer.LIKELY),
        ("wooden crib zx-1005", Answer.LIKELY),
        ("zorbex qt77b", Answer.LIKELY),
        ("bright home high chair 255", Answer.LIKELY),
        ("zorbex crib", Answer.CHECK),
        ("zorbx crib", Answer.CHECK),
        ("bright home chair", Answer.CHECK),
        # A different model may just be missing from the notice text.
        ("zorbex crib zx-9999", Answer.CHECK),
        ("zorbex heater", Answer.NONE),
        ("wooden crib", Answer.NONE),
        ("high chair 255", Answer.NONE),
        ("box of pencils", Answer.NONE),
        ("", Answer.NONE),
    ],
)
def test_answers(connection, item, expected):
    assert check_item(connection, item).answer == expected


def test_vague_items_get_a_hint(connection):
    assert "brand" in check_item(connection, "wooden crib").note
    assert "kind of product" in check_item(connection, "zorbex").note
    assert check_item(connection, "zorbex heater").note == ""


def test_match_links_to_the_notice_and_gives_reasons(connection):
    match = check_item(connection, "zorbex crib").matches[0]
    assert match.url == "https://example.com"
    assert "Same brand: zorbex" in match.reasons
