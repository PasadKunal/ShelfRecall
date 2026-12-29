"""Saved lists, and the matches found for them."""

from collections.abc import Iterable
from typing import Any
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .matcher import MAX_MATCHES, Answer, Result, check_item

MAX_LISTS = 3


class TooManyLists(Exception):
    pass


def check_all(
    connection: psycopg.Connection, items: Iterable[tuple[int, str]]
) -> dict[int, Result]:
    # Every match is kept, not just the best few. Otherwise a new recall that
    # comes sixth would never be noticed.
    return {id_: check_item(connection, text, limit=None) for id_, text in items}


def store_results(
    connection: psycopg.Connection, list_id: UUID, results: dict[int, Result], seen: bool
) -> int:
    """Save the latest answers and return how many matches are new.

    New matches are queued as alerts if the owner asked for them, unless they are
    `seen`: found while the owner was saving the list. Everything happens in the
    caller's transaction, so a match and its alert are saved together or not at all.
    """
    # Edits and deletes lock the list too, so its items can't change halfway.
    if not connection.execute(
        "SELECT id FROM watchlists WHERE id = %s FOR UPDATE", (list_id,)
    ).fetchone():
        return 0
    found = Jsonb(
        [
            {
                "item_id": item_id,
                "recall_id": match.recall_id,
                "answer": match.answer,
                "reasons": match.reasons,
                "score": match.score,
            }
            for item_id, result in results.items()
            for match in result.matches
        ]
    )
    columns = "(item_id bigint, recall_id bigint, answer text, reasons text[], score real)"
    connection.execute(
        f"""
        UPDATE matches m SET current = false
        WHERE m.item_id = ANY(%s) AND m.current AND NOT EXISTS (
            SELECT FROM jsonb_to_recordset(%s) AS f {columns}
            WHERE f.item_id = m.item_id AND f.recall_id = m.recall_id)
        """,
        (list(results), found),
    )
    connection.execute(
        f"""
        UPDATE matches m
        SET answer = f.answer, reasons = f.reasons, score = f.score, current = true
        FROM jsonb_to_recordset(%s) AS f {columns}
        WHERE f.item_id = m.item_id AND f.recall_id = m.recall_id
          AND (m.answer, m.reasons, m.score, m.current)
              IS DISTINCT FROM (f.answer, f.reasons, f.score, true)
        """,
        (found,),
    )
    new = [
        id_
        for (id_,) in connection.execute(
            f"""
            INSERT INTO matches (item_id, recall_id, answer, reasons, score, seen_at)
            SELECT f.item_id, f.recall_id, f.answer, f.reasons, f.score,
                   CASE WHEN %s THEN now() END
            FROM jsonb_to_recordset(%s) AS f {columns}
            -- Skips items deleted, and recalls that expired, since the check.
            JOIN watch_items i ON i.id = f.item_id AND i.watchlist_id = %s
            JOIN recalls r ON r.id = f.recall_id
            ON CONFLICT (item_id, recall_id) DO NOTHING
            RETURNING id
            """,
            (seen, found, list_id),
        )
    ]
    if not seen:
        connection.execute(
            """
            INSERT INTO outbox (match_id, contents)
            SELECT m.id, jsonb_build_object(
                'list_id', w.id, 'list_name', w.name, 'item', i.text,
                'answer', m.answer, 'reasons', m.reasons, 'source', r.source,
                'recall_number', r.recall_number, 'title', r.title,
                'recall_date', r.recall_date, 'url', r.url)
            FROM matches m
            JOIN watch_items i ON i.id = m.item_id
            JOIN watchlists w ON w.id = i.watchlist_id
            JOIN recalls r ON r.id = m.recall_id
            WHERE m.id = ANY(%s) AND w.alerts
            """,
            (new,),
        )
    connection.execute(
        """
        UPDATE watch_items i SET note = f.note
        FROM jsonb_to_recordset(%s) AS f (id bigint, note text)
        WHERE i.id = f.id AND i.note <> f.note
        """,
        (Jsonb([{"id": id_, "note": result.note} for id_, result in results.items()]),),
    )
    return len(new)


def _set_items(connection: psycopg.Connection, list_id: UUID, texts: list[str]) -> None:
    """Make the list hold exactly these items, and check the ones that are new.

    Items that stay keep their matches, so old news isn't reported again.
    """
    texts = list(dict.fromkeys(texts))
    connection.execute(
        "DELETE FROM watch_items WHERE watchlist_id = %s AND text <> ALL(%s)",
        (list_id, texts),
    )
    before = {
        id_
        for (id_,) in connection.execute(
            "SELECT id FROM watch_items WHERE watchlist_id = %s", (list_id,)
        )
    }
    items = connection.execute(
        """
        INSERT INTO watch_items (watchlist_id, position, text)
        SELECT %s, position, text
        FROM unnest(%s::text[]) WITH ORDINALITY AS typed (text, position)
        ON CONFLICT (watchlist_id, text) DO UPDATE SET position = EXCLUDED.position
        RETURNING id, text
        """,
        (list_id, texts),
    ).fetchall()
    added = check_all(connection, [item for item in items if item[0] not in before])
    store_results(connection, list_id, added, seen=True)


def create_list(
    connection: psycopg.Connection, user_id: UUID, name: str, items: list[str], alerts: bool
) -> UUID:
    # Locking the user keeps two saves at once from both passing the limit.
    connection.execute("SELECT FROM users WHERE id = %s FOR UPDATE", (user_id,))
    (count,) = connection.execute(
        "SELECT count(*) FROM watchlists WHERE user_id = %s", (user_id,)
    ).fetchone()
    if count >= MAX_LISTS:
        raise TooManyLists
    (list_id,) = connection.execute(
        "INSERT INTO watchlists (user_id, name, alerts) VALUES (%s, %s, %s) RETURNING id",
        (user_id, name, alerts),
    ).fetchone()
    _set_items(connection, list_id, items)
    return list_id


def update_list(
    connection: psycopg.Connection,
    user_id: UUID,
    list_id: UUID,
    name: str,
    items: list[str],
    alerts: bool,
) -> bool:
    """Returns False if this user has no such list."""
    changed = connection.execute(
        "UPDATE watchlists SET name = %s, alerts = %s WHERE id = %s AND user_id = %s",
        (name, alerts, list_id, user_id),
    )
    if not changed.rowcount:
        return False
    _set_items(connection, list_id, items)
    return True


def delete_list(connection: psycopg.Connection, user_id: UUID, list_id: UUID) -> bool:
    deleted = connection.execute(
        "DELETE FROM watchlists WHERE id = %s AND user_id = %s", (list_id, user_id)
    )
    return bool(deleted.rowcount)


def stop_alerts(connection: psycopg.Connection, stop_token: UUID) -> bool:
    """Turn emails off for all of one person's lists. Returns False for a wrong token."""
    user = connection.execute(
        "SELECT id FROM users WHERE stop_token = %s", (stop_token,)
    ).fetchone()
    if user is None:
        return False
    connection.execute("UPDATE watchlists SET alerts = false WHERE user_id = %s", user)
    return True


def mark_seen(
    connection: psycopg.Connection, user_id: UUID, list_id: UUID, match_ids: list[int]
) -> None:
    """Only the matches that were on the page. One found since then stays new."""
    connection.execute(
        """
        UPDATE matches m SET seen_at = now()
        FROM watch_items i JOIN watchlists w ON w.id = i.watchlist_id
        WHERE i.id = m.item_id AND w.id = %s AND w.user_id = %s
          AND m.id = ANY(%s) AND m.seen_at IS NULL
        """,
        (list_id, user_id, match_ids),
    )


def get_lists(connection: psycopg.Connection, user_id: UUID) -> list[dict[str, Any]]:
    with connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """
            SELECT w.id, w.name, w.alerts, w.checked_at,
                   count(DISTINCT i.id) AS items,
                   count(DISTINCT i.id) FILTER (WHERE m.answer = 'Likely match') AS likely,
                   count(DISTINCT i.id) FILTER (WHERE m.answer IS NOT NULL) AS matched,
                   count(DISTINCT i.id) FILTER (WHERE m.id IS NULL AND i.note <> '')
                       AS unclear,
                   count(m.id) FILTER (WHERE m.seen_at IS NULL) AS new
            FROM watchlists w
            LEFT JOIN watch_items i ON i.watchlist_id = w.id
            LEFT JOIN matches m ON m.item_id = i.id AND m.current
            WHERE w.user_id = %s
            GROUP BY w.id ORDER BY w.created_at, w.id
            """,
            (user_id,),
        ).fetchall()


def get_list(
    connection: psycopg.Connection, user_id: UUID, list_id: UUID
) -> dict[str, Any] | None:
    """The list with its answers: the best few matches per item, and all new ones."""
    with connection.cursor(row_factory=dict_row) as cursor:
        found = cursor.execute(
            """
            SELECT id, name, alerts, checked_at FROM watchlists
            WHERE id = %s AND user_id = %s
            """,
            (list_id, user_id),
        ).fetchone()
        if found is None:
            return None
        items = cursor.execute(
            """
            SELECT id, text AS item, note FROM watch_items
            WHERE watchlist_id = %s ORDER BY position
            """,
            (list_id,),
        ).fetchall()
        matches = cursor.execute(
            """
            SELECT * FROM (
                SELECT m.id, m.item_id, m.answer, m.reasons, m.seen_at IS NULL AS new,
                       r.recall_number, r.title, r.url, r.recall_date,
                       row_number() OVER (
                           PARTITION BY m.item_id
                           ORDER BY m.seen_at IS NULL DESC, m.answer = 'Likely match' DESC,
                                    m.score DESC, r.recall_date DESC) AS place
                FROM matches m
                JOIN recalls r ON r.id = m.recall_id
                JOIN watch_items i ON i.id = m.item_id
                WHERE i.watchlist_id = %s AND m.current
            ) AS ranked
            WHERE place <= %s OR new ORDER BY place
            """,
            (list_id, MAX_MATCHES),
        ).fetchall()
    by_item: dict[int, list] = {item["id"]: [] for item in items}
    for match in matches:
        by_item[match["item_id"]].append(match)
    for item in items:
        item["matches"] = by_item[item["id"]]
        answers = {match["answer"] for match in item["matches"]}
        unmatched = Answer.DETAIL if item["note"] else Answer.NONE
        item["answer"] = next((a for a in Answer if a in answers), unmatched)
    return found | {"results": items}
