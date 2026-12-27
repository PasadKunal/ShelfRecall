"""Made-up recalls inside a transaction that is always rolled back."""

import os

import psycopg
import pytest

from shelfrecall_api.check import LOCAL_DATABASE

COMMON = """crib cribs wooden high chair chairs heater box of pencils bright home
folding stroller clip fan fans pizza""".split()


def add_recall(
    connection, number, title, product, brands, models=(), upcs=(), text="", source="cpsc"
):
    recall_id = connection.execute(
        """
        INSERT INTO recalls (source, recall_number, title, description, recall_date,
                             url, models, upcs)
        VALUES (%s, %s, %s, %s, '2026-01-01', 'https://example.com', %s, %s)
        RETURNING id
        """,
        (source, number, title, text, list(models), list(upcs)),
    ).fetchone()[0]
    connection.execute(
        "INSERT INTO recalled_products (recall_id, name) VALUES (%s, %s)",
        (recall_id, product),
    )
    for brand in brands:
        connection.execute(
            "INSERT INTO recall_brands VALUES (%s, %s)", (recall_id, brand)
        )


def index_words(connection):
    """The same word index the fetchers build, over the made-up recalls."""
    connection.execute("DELETE FROM recall_words")
    connection.execute(
        """
        INSERT INTO recall_words
        SELECT r.id, setweight(to_tsvector('english', r.title || ' ' || p.name), 'A')
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        """
    )
    connection.execute("DELETE FROM word_counts")
    connection.execute(
        """
        INSERT INTO word_counts
        SELECT word, ndoc FROM ts_stat('SELECT words FROM recall_words')
        """
    )


@pytest.fixture
def connection():
    url = os.environ.get("DATABASE_URL")
    try:
        connection = psycopg.connect(url or LOCAL_DATABASE, connect_timeout=2)
    except psycopg.OperationalError:
        # Skipping is for local work. When a database was asked for, it must be there.
        if url:
            raise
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
    add_recall(connection, "T-3", "Vextor Recalls Fans", "Folding Stroller Clip Fans", ["vextor"])
    add_recall(connection, "T-4", "Kwopel Recalls Pizza", "Kwopel Pizza", ["kwopel"], source="fsis")
    index_words(connection)
    yield connection
    connection.rollback()
    connection.close()
