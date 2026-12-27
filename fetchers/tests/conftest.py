import os

import psycopg
import pytest

from shelfrecall_fetchers.load import LOCAL_DATABASE


@pytest.fixture
def connection():
    """A database connection whose changes are always rolled back."""
    url = os.environ.get("DATABASE_URL")
    try:
        connection = psycopg.connect(url or LOCAL_DATABASE, connect_timeout=2)
    except psycopg.OperationalError:
        # Skipping is for local work. When a database was asked for, it must be there.
        if url:
            raise
        pytest.skip("local database is not running")
    yield connection
    connection.rollback()
    connection.close()
