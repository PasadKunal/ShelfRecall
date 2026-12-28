"""What more than one part of the API needs from a request."""

import os
import secrets
from collections.abc import Iterator
from datetime import date, datetime
from typing import Annotated

import psycopg
from fastapi import Depends, Header, HTTPException, Request
from pydantic import BaseModel, StringConstraints

MAX_ITEM_LENGTH = 300

NOTICE = (
    "No match found does not mean a product is safe. It means we found nothing in "
    "the sources listed here. Always read the official notice."
)

Item = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_ITEM_LENGTH),
]


class Source(BaseModel):
    source: str
    recalls: int
    newest_recall: date
    last_updated: datetime


def get_connection(request: Request) -> Iterator[psycopg.Connection]:
    with request.app.state.pool.connection() as connection:
        yield connection


# Finishing before the answer is sent means "saved" is only said once it is true.
Connection = Annotated[psycopg.Connection, Depends(get_connection, scope="function")]


def check_site_key(x_site_key: Annotated[str, Header()] = "") -> bool:
    """Refuse anyone but our website. Returns False when no key has been set."""
    site_key = os.environ.get("SITE_KEY")
    if not site_key:
        return False
    if not secrets.compare_digest(x_site_key.encode(), site_key.encode()):
        raise HTTPException(403, "This API is only open to the ShelfRecall website.")
    return True


def require_site_key(has_key: Annotated[bool, Depends(check_site_key)]) -> None:
    """Accounts stay closed without a key. Anyone could sign in as anyone."""
    if not has_key:
        raise HTTPException(503, "Set SITE_KEY to use accounts.")


def get_sources(connection: Connection) -> list[Source]:
    rows = connection.execute(
        """
        SELECT source, count(*), max(recall_date), max(fetched_at)
        FROM recalls WHERE EXISTS (SELECT FROM recall_words)
        GROUP BY source ORDER BY source
        """
    ).fetchall()
    # With no data, or no word index, every item would come back as "No match found".
    if not rows:
        raise HTTPException(503, "Recall data has not been loaded.")
    return [
        Source(source=name, recalls=count, newest_recall=newest, last_updated=updated)
        for name, count, newest, updated in rows
    ]


Sources = Annotated[list[Source], Depends(get_sources, scope="function")]
