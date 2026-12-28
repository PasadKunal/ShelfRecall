"""Sign in with a link sent by email, so there are no passwords to store.

The website sends the email. This only makes and checks the secrets, and stores
them as hashes.
"""

import hashlib
import secrets

import psycopg

LINK_MINUTES = 15
SESSION_DAYS = 30

# Stops someone from flooding a stranger's inbox, or using up the day's emails.
LINKS_PER_EMAIL = 5
LINKS_PER_DAY = 400


class TooManyLinks(Exception):
    pass


def _hash(token: str) -> bytes:
    # The tokens are long and random, so a slow password hash adds nothing.
    return hashlib.sha256(token.encode()).digest()


def create_link(connection: psycopg.Connection, email: str) -> str:
    """Return the secret for a sign-in link. The account is only made once it's used."""
    # Two requests at once would otherwise both pass the count.
    connection.execute("LOCK TABLE sign_in_links IN EXCLUSIVE MODE")
    for_email, for_everyone = connection.execute(
        """
        SELECT count(*) FILTER (WHERE email = %s AND created_at > now() - interval '1 hour'),
               count(*)
        FROM sign_in_links WHERE created_at > now() - interval '1 day'
        """,
        (email,),
    ).fetchone()
    if for_email >= LINKS_PER_EMAIL or for_everyone >= LINKS_PER_DAY:
        raise TooManyLinks
    token = secrets.token_urlsafe(32)
    connection.execute(
        """
        INSERT INTO sign_in_links (token_hash, email, expires_at)
        VALUES (%s, %s, now() + make_interval(mins => %s))
        """,
        (_hash(token), email, LINK_MINUTES),
    )
    return token


def use_link(connection: psycopg.Connection, token: str) -> str | None:
    """Trade a link for a session. Returns None if it is wrong, old or already used."""
    # One statement, so a link opened twice at the same moment still works once.
    row = connection.execute(
        """
        UPDATE sign_in_links SET used_at = now()
        WHERE token_hash = %s AND used_at IS NULL AND expires_at > now()
        RETURNING email
        """,
        (_hash(token),),
    ).fetchone()
    if row is None:
        return None
    user_id = connection.execute(
        """
        INSERT INTO users (email) VALUES (%s)
        ON CONFLICT (email) DO UPDATE SET email = EXCLUDED.email
        RETURNING id
        """,
        row,
    ).fetchone()[0]
    session = secrets.token_urlsafe(32)
    connection.execute(
        """
        INSERT INTO sessions (token_hash, user_id, expires_at)
        VALUES (%s, %s, now() + make_interval(days => %s))
        """,
        (_hash(session), user_id, SESSION_DAYS),
    )
    return session


def find_user(connection: psycopg.Connection, session: str) -> tuple | None:
    """Return the user's id and email, or None if they aren't signed in."""
    return connection.execute(
        """
        SELECT u.id, u.email FROM sessions s JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = %s AND s.expires_at > now()
        """,
        (_hash(session),),
    ).fetchone()


def end_session(connection: psycopg.Connection, session: str) -> None:
    connection.execute("DELETE FROM sessions WHERE token_hash = %s", (_hash(session),))


def delete_user(connection: psycopg.Connection, user_id, email: str) -> None:
    """Delete the account, and with it every session, list, match and waiting alert."""
    connection.execute("DELETE FROM users WHERE id = %s", (user_id,))
    connection.execute("DELETE FROM sign_in_links WHERE email = %s", (email,))


def remove_expired(connection: psycopg.Connection) -> None:
    connection.execute("DELETE FROM sessions WHERE expires_at < now()")
    connection.execute(
        "DELETE FROM sign_in_links WHERE created_at < now() - interval '1 day'"
    )
