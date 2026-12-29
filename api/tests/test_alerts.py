"""Emails about new matches."""

import smtplib

import pytest
from test_saved import client, new_recall, saved_id, sign_in  # noqa: F401

from shelfrecall_api import alerts
from shelfrecall_api.alerts import send_alerts, write_email
from shelfrecall_api.recheck import recheck

SENDER = "shelfrecall@example.com"


@pytest.fixture
def inbox():
    return []


def run(connection, inbox):
    return send_alerts(connection, SENDER, inbox.append)


def with_new_match(client, connection, email="owner@example.com", **options):  # noqa: F811
    who = sign_in(client, email)
    list_id = saved_id(client, who, **options)
    new_recall(connection)
    recheck(connection)
    return who, f"/lists/{list_id}"


def stop_token(connection):
    return str(connection.execute("SELECT stop_token FROM users").fetchone()[0])


def test_a_new_match_is_emailed_once(client, connection, inbox):  # noqa: F811
    with_new_match(client, connection)
    assert run(connection, inbox) == (1, 1, 0)
    assert run(connection, inbox) == (0, 0, 0)
    (message,) = inbox
    assert message["To"] == "owner@example.com"
    assert message["Subject"] == "1 new possible recall in your saved lists"
    text = message.get_content()
    assert "zorbex crib (list: Room 1)" in text
    assert "https://example.com" in text
    assert "January 1, 2026" in text
    assert f"/stop-emails#{stop_token(connection)}" in text
    assert "safe" not in text


def test_one_person_gets_one_email_for_all_lists(client, connection, inbox):  # noqa: F811
    who = sign_in(client)
    for name in ("Room 1", "Room 2"):
        saved_id(client, who, name=name)
    saved_id(client, sign_in(client, "other@example.com"), name="Garage")
    new_recall(connection)
    recheck(connection)
    assert run(connection, inbox) == (2, 3, 0)
    texts = {message["To"]: message.get_content() for message in inbox}
    assert "Room 1" in texts["owner@example.com"] and "Room 2" in texts["owner@example.com"]
    assert "Garage" not in texts["owner@example.com"]
    assert "Room" not in texts["other@example.com"]


def test_a_match_already_seen_is_not_emailed(client, connection, inbox):  # noqa: F811
    who, path = with_new_match(client, connection)
    found = client.get(path, headers=who).json()["results"][0]["matches"]
    client.post(f"{path}/seen", json={"matches": [m["id"] for m in found]}, headers=who)
    assert run(connection, inbox) == (0, 0, 0)


def test_the_link_in_the_email_stops_them(client, connection, inbox):  # noqa: F811
    who, path = with_new_match(client, connection)
    body = {"token": stop_token(connection)}
    assert client.post("/stop-alerts", json=body).status_code == 204
    assert client.get(path, headers=who).json()["alerts"] is False
    assert run(connection, inbox) == (0, 0, 0)
    # Turning them back on doesn't bring old news.
    connection.execute("UPDATE watchlists SET alerts = true")
    assert run(connection, inbox) == (0, 0, 0)


def test_a_wrong_stop_link_changes_nothing(client, connection):  # noqa: F811
    who, path = with_new_match(client, connection)
    made_up = {"token": "00000000-0000-0000-0000-000000000000"}
    assert client.post("/stop-alerts", json=made_up).status_code == 404
    assert client.post("/stop-alerts", json={"token": "x"}).status_code == 422
    assert client.get(path, headers=who).json()["alerts"] is True


def test_a_failed_email_is_tried_again(client, connection, inbox, capsys):  # noqa: F811
    with_new_match(client, connection)

    def broken(message):
        raise smtplib.SMTPRecipientsRefused({"owner@example.com": (550, b"no")})

    assert send_alerts(connection, SENDER, broken) == (0, 0, 1)
    assert "owner" not in capsys.readouterr().err
    assert run(connection, inbox) == (1, 1, 0)


def test_a_wrong_password_stops_the_job(client, connection, inbox):  # noqa: F811
    with_new_match(client, connection)

    def refused(message):
        raise smtplib.SMTPAuthenticationError(535, b"no")

    with pytest.raises(SystemExit):
        send_alerts(connection, SENDER, refused)
    assert run(connection, inbox) == (1, 1, 0)


def test_an_alert_nobody_could_deliver_is_dropped(client, connection, inbox):  # noqa: F811
    with_new_match(client, connection)
    connection.execute("UPDATE outbox SET created_at = now() - interval '15 days'")
    assert run(connection, inbox) == (0, 0, 0)


def test_the_daily_limit_leaves_the_rest_waiting(
    client, connection, inbox, monkeypatch  # noqa: F811
):
    monkeypatch.setattr(alerts, "MAX_EMAILS", 1)
    saved_id(client, sign_in(client, "a@example.com"))
    saved_id(client, sign_in(client, "b@example.com"))
    new_recall(connection)
    recheck(connection)
    assert run(connection, inbox) == (1, 1, 0)
    assert run(connection, inbox) == (1, 1, 0)
    assert {message["To"] for message in inbox} == {"a@example.com", "b@example.com"}


def test_a_long_email_is_cut_short():
    alert = {
        "item": "crib", "list_name": "Room", "answer": "Likely match", "title": "Cribs",
        "recall_date": "2026-01-01", "url": "https://example.com",
    }
    text = write_email(SENDER, "a@example.com", "t", [alert] * 25).get_content()
    assert text.count("Stop using it") == 20
    assert "And 5 more" in text


@pytest.mark.parametrize(("option", "subject"), [("--test", "test"), ("--failed", "failed")])
def test_notes_only_go_to_our_own_mailbox(monkeypatch, inbox, option, subject):
    monkeypatch.setenv("GMAIL_USER", SENDER)
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "aaaa bbbb")
    monkeypatch.setenv("RUN_URL", "https://example.com/run")
    monkeypatch.setattr(alerts, "gmail", lambda user, password: inbox.append)
    monkeypatch.setattr("sys.argv", ["alerts", option])
    alerts.main()
    (message,) = inbox
    assert message["To"] == SENDER
    assert subject in message["Subject"]
    assert ("https://example.com/run" in message.get_content()) == (option == "--failed")


def test_nothing_is_sent_without_a_mailbox(monkeypatch, capsys):
    monkeypatch.delenv("GMAIL_USER", raising=False)
    monkeypatch.setattr("sys.argv", ["alerts"])
    alerts.main()
    assert "not set up" in capsys.readouterr().out
