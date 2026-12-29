"""Email people about new matches in their saved lists. Runs after the daily check.

Usage: python -m shelfrecall_api.alerts [--test | --failed]

With --test or --failed it only emails the sending mailbox itself: to show that it works, or
to say that the daily job failed.

Needs GMAIL_USER and GMAIL_APP_PASSWORD. Without them the alerts stay waiting.
The logs of this job are public. Print totals only, never items or addresses.
"""

import os
import smtplib
import sys
from collections.abc import Callable
from datetime import date
from email.headerregistry import Address
from email.message import EmailMessage
from uuid import UUID

import psycopg

from .check import LOCAL_DATABASE
from .matcher import Answer

SITE = "https://shelfrecall.vercel.app"

# Gmail allows about 500 emails a day, and sign-in links can use 400 of them.
MAX_EMAILS = 90
MAX_SHOWN = 20
# After this we stop trying. The match is still marked as new on the site.
MAX_DAYS_WAITING = 14

ADVICE = {
    Answer.LIKELY: "Likely match. Stop using it and read the official notice.",
    Answer.CHECK: "Check this. Compare the label with the official notice.",
}

Send = Callable[[EmailMessage], None]


def write_email(sender: str, to: str, stop_token: UUID, alerts: list[dict]) -> EmailMessage:
    count = len(alerts)
    what = "1 new possible recall" if count == 1 else f"{count} new possible recalls"
    parts = [f"We found {what} in your saved lists."]
    for alert in alerts[:MAX_SHOWN]:
        when = date.fromisoformat(alert["recall_date"])
        parts.append(
            f"{alert['item']} (list: {alert['list_name']})\n"
            f"{ADVICE[Answer(alert['answer'])]}\n"
            f"{alert['title']}, {when:%B} {when.day}, {when.year}\n"
            f"{alert['url']}"
        )
    if count > MAX_SHOWN:
        parts.append(f"And {count - MAX_SHOWN} more, on the site.")
    stop = f"{SITE}/stop-emails#{stop_token}"
    parts += [
        f"See your lists: {SITE}/lists",
        "ShelfRecall can be wrong and can miss recalls. Always read the official notice.",
        f"Stop these emails: {stop}",
    ]

    message = EmailMessage()
    # Nothing the person typed goes in the subject, since phones show it when locked.
    message["Subject"] = f"{what} in your saved lists"
    message["From"] = Address("ShelfRecall", addr_spec=sender)
    message["To"] = Address(addr_spec=to)
    message["List-Unsubscribe"] = f"<{stop}>"
    message["Auto-Submitted"] = "auto-generated"
    message.set_content("\n\n".join(parts) + "\n")
    return message


def _send_to(connection: psycopg.Connection, user_id: UUID, sender: str, send: Send) -> int:
    """Send one person everything that is waiting. Returns how many alerts that was."""
    with connection.transaction():
        rows = connection.execute(
            """
            SELECT o.event_id, o.contents, u.email, u.stop_token
            FROM outbox o
            JOIN matches m ON m.id = o.match_id
            JOIN watch_items i ON i.id = m.item_id
            JOIN watchlists w ON w.id = i.watchlist_id
            JOIN users u ON u.id = w.user_id
            WHERE u.id = %s AND o.sent_at IS NULL AND m.current
              AND w.alerts AND m.seen_at IS NULL
            ORDER BY m.answer = 'Likely match' DESC, w.created_at, i.position, m.score DESC
            FOR UPDATE OF o SKIP LOCKED
            """,
            (user_id,),
        ).fetchall()
        if not rows:
            return 0
        *_, email, stop_token = rows[0]
        connection.execute(
            "UPDATE outbox SET sent_at = now() WHERE event_id = ANY(%s)",
            ([row[0] for row in rows],),
        )
        # Last, so a failed email leaves the alerts waiting. If the connection to the
        # database breaks right after this, the email is sent again tomorrow. That is
        # better than an alert nobody gets.
        send(write_email(sender, email, stop_token, [row[1] for row in rows]))
    return len(rows)


def send_alerts(connection: psycopg.Connection, sender: str, send: Send) -> tuple[int, int, int]:
    """Return how many emails were sent, how many alerts they held, and how many failed."""
    # No longer wanted. Turning emails back on later shouldn't bring old news.
    connection.execute(
        """
        DELETE FROM outbox o USING matches m, watch_items i, watchlists w
        WHERE o.sent_at IS NULL AND m.id = o.match_id AND i.id = m.item_id
          AND w.id = i.watchlist_id
          AND (m.seen_at IS NOT NULL OR NOT w.alerts
               OR o.created_at < now() - make_interval(days => %s))
        """,
        (MAX_DAYS_WAITING,),
    )
    # Longest wait first, in case there are more people than emails.
    people = connection.execute(
        """
        SELECT w.user_id FROM outbox o
        JOIN matches m ON m.id = o.match_id
        JOIN watch_items i ON i.id = m.item_id
        JOIN watchlists w ON w.id = i.watchlist_id
        WHERE o.sent_at IS NULL AND m.current
        GROUP BY w.user_id ORDER BY min(o.created_at) LIMIT %s
        """,
        (MAX_EMAILS,),
    ).fetchall()
    emails = alerts = failed = 0
    for (user_id,) in people:
        try:
            sent = _send_to(connection, user_id, sender, send)
        except smtplib.SMTPAuthenticationError:
            # The rest would fail too, and Gmail locks out repeated tries.
            raise SystemExit("Gmail refused the sign-in.") from None
        except (OSError, ValueError) as error:
            # Only the type is printed, because the message can quote an address.
            print(f"An email failed: {type(error).__name__}", file=sys.stderr)
            failed += 1
        else:
            emails += bool(sent)
            alerts += sent
    return emails, alerts, failed


def gmail(user: str, password: str) -> Send:
    def send(message: EmailMessage) -> None:
        with smtplib.SMTP_SSL("smtp.gmail.com", timeout=30) as server:
            server.login(user, password)
            server.send_message(message)

    return send


def write_note(sender: str, failed: bool) -> EmailMessage:
    """To the mailbox we send from, for whoever runs the site."""
    message = EmailMessage()
    message["Subject"] = "ShelfRecall daily job failed" if failed else "ShelfRecall test email"
    message["From"] = Address("ShelfRecall", addr_spec=sender)
    message["To"] = Address(addr_spec=sender)
    message.set_content(
        "Part of the daily job failed, so some recalls or saved lists may not be up to date.\n\n"
        f"See what went wrong: {os.environ.get('RUN_URL', 'the Actions page on GitHub')}\n\n"
        "It runs again tomorrow. To try sooner, open that page and choose Re-run failed jobs.\n"
        if failed
        else "Alert emails can be sent. This is only a test, not about a recall.\n"
    )
    return message


def main() -> None:
    user = os.environ.get("GMAIL_USER", "").strip()
    # Google shows app passwords with spaces in them.
    password = "".join(os.environ.get("GMAIL_APP_PASSWORD", "").split())
    failed_job = "--failed" in sys.argv
    note_only = failed_job or "--test" in sys.argv
    if not user or not password:
        if note_only:
            raise SystemExit("GMAIL_USER or GMAIL_APP_PASSWORD is missing.")
        print("Alert emails are not set up, so none were sent.")
        return
    if note_only:
        try:
            gmail(user, password)(write_note(user, failed_job))
        except (OSError, ValueError) as error:
            raise SystemExit(f"The email failed: {type(error).__name__}") from None
        print("Sent an email to the sending mailbox")
        return
    url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE
    # Autocommit, so each email is recorded on its own.
    with psycopg.connect(url, autocommit=True) as connection:
        emails, alerts, failed = send_alerts(connection, user, gmail(user, password))
    print(f"Sent {emails} emails with {alerts} alerts")
    if failed:
        raise SystemExit(f"Not sent: {failed} emails")


if __name__ == "__main__":
    main()
