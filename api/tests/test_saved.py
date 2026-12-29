"""Sign-in, saved lists and the daily check."""

import pytest
from conftest import add_recall, index_words
from fastapi.testclient import TestClient

from shelfrecall_api import accounts, saved, watchlists
from shelfrecall_api.app import app
from shelfrecall_api.deps import get_connection
from shelfrecall_api.limits import RateLimiter
from shelfrecall_api.recheck import recheck

KEY = {"X-Site-Key": "secret"}


@pytest.fixture
def client(connection, monkeypatch):
    monkeypatch.setenv("SITE_KEY", "secret")
    monkeypatch.setattr(saved, "links_per_visitor", RateLimiter(100, 60))
    monkeypatch.setattr(saved, "saves_per_user", RateLimiter(100, 60))
    # Rolled back with everything else.
    connection.execute("DELETE FROM users")
    connection.execute("DELETE FROM sign_in_links")
    app.dependency_overrides[get_connection] = lambda: connection
    yield TestClient(app, headers=KEY)
    app.dependency_overrides.clear()


def ask_for_link(client, email):
    return client.post("/sign-in-links", json={"email": email})


def sign_in(client, email="owner@example.com"):
    token = ask_for_link(client, email).json()["token"]
    session = client.post("/sessions", json={"token": token}).json()["token"]
    return {"X-Session": session}


def save(client, who, items=("zorbex crib",), name="Room 1", alerts=True):
    body = {"name": name, "items": list(items), "alerts": alerts}
    return client.post("/lists", json=body, headers=who)


def saved_id(client, who, **options):
    return save(client, who, **options).json()["id"]


def outbox(connection):
    return [
        contents
        for (contents,) in connection.execute("SELECT contents FROM outbox ORDER BY created_at")
    ]


def new_recall(connection, number="T-9"):
    add_recall(
        connection, number, "Zorbex Recalls More Cribs", "Zorbex Folding Cribs", ["zorbex"]
    )
    index_words(connection)


# Signing in


def test_a_link_works_once(client):
    token = ask_for_link(client, "owner@example.com").json()["token"]
    assert client.post("/sessions", json={"token": token}).status_code == 201
    assert client.post("/sessions", json={"token": token}).status_code == 401


def test_an_old_link_fails(client, connection):
    token = ask_for_link(client, "owner@example.com").json()["token"]
    connection.execute("UPDATE sign_in_links SET expires_at = now()")
    assert client.post("/sessions", json={"token": token}).status_code == 401


def test_a_made_up_link_or_session_fails(client):
    assert client.post("/sessions", json={"token": "x"}).status_code == 401
    assert client.get("/account").status_code == 401
    assert client.get("/account", headers={"X-Session": "x"}).status_code == 401


def test_secrets_are_not_stored(client, connection):
    session = sign_in(client)["X-Session"]
    (stored,) = connection.execute("SELECT token_hash FROM sessions").fetchone()
    assert session.encode() not in stored
    assert stored == accounts._hash(session)


def test_an_old_session_fails(client, connection):
    who = sign_in(client)
    connection.execute("UPDATE sessions SET expires_at = now()")
    assert client.get("/account", headers=who).status_code == 401


def test_signing_out_ends_the_session(client):
    who = sign_in(client)
    assert client.delete("/sessions", headers=who).status_code == 204
    assert client.get("/account", headers=who).status_code == 401


def test_capitals_in_an_address_are_the_same_account(client):
    saved_id(client, sign_in(client, "Owner@Example.com"))
    account = client.get("/account", headers=sign_in(client, "owner@example.com")).json()
    assert account["email"] == "owner@example.com"
    assert len(account["lists"]) == 1


@pytest.mark.parametrize(
    "email",
    ["", "owner", "a@b", "a@example.com,b@example.com", "A <a@example.com>",
     "a@example.com\nBcc: b@example.com", "a b@example.com"],
)
def test_bad_addresses_are_refused(client, email):
    assert ask_for_link(client, email).status_code == 422


def test_an_inbox_cannot_be_flooded(client):
    for _ in range(accounts.LINKS_PER_EMAIL):
        assert ask_for_link(client, "owner@example.com").status_code == 201
    assert ask_for_link(client, "OWNER@example.com").status_code == 429
    assert ask_for_link(client, "other@example.com").status_code == 201


def test_one_visitor_cannot_ask_for_many_links(client, monkeypatch):
    monkeypatch.setattr(saved, "links_per_visitor", RateLimiter(1, 60))
    assert ask_for_link(client, "a@example.com").status_code == 201
    assert ask_for_link(client, "b@example.com").status_code == 429


def test_accounts_are_closed_without_the_key(client, monkeypatch):
    who = sign_in(client)
    outsider = TestClient(app)
    assert outsider.get("/account", headers=who).status_code == 403
    assert ask_for_link(outsider, "owner@example.com").status_code == 403
    monkeypatch.delenv("SITE_KEY")
    assert outsider.get("/account", headers=who).status_code == 503
    assert ask_for_link(outsider, "owner@example.com").status_code == 503


# Lists


def test_a_saved_list_comes_back_with_its_answers(client):
    who = sign_in(client)
    items = ["box of pencils", "zorbex ZX-1005 crib", "zorbex crib", "box of pencils"]
    found = client.get(f"/lists/{saved_id(client, who, items=items)}", headers=who).json()
    assert [(r["item"], r["answer"]) for r in found["results"]] == [
        ("box of pencils", "Need more detail"),
        ("zorbex ZX-1005 crib", "Likely match"),
        ("zorbex crib", "Check this"),
    ]
    match = found["results"][1]["matches"][0]
    assert match["url"] == "https://example.com" and not match["new"]
    (summary,) = client.get("/account", headers=who).json()["lists"]
    assert (summary["items"], summary["likely"], summary["matched"]) == (3, 1, 2)
    assert (summary["unclear"], summary["new"]) == (1, 0)


def test_a_saved_list_gives_the_same_answers_as_a_check(client):
    items = ["zorbex crib", "crib", "vextor stroller fan", "kwopel pizza", "pencils"]
    who = sign_in(client)
    kept = client.get(f"/lists/{saved_id(client, who, items=items)}", headers=who).json()
    checked = client.post("/check", json={"items": items}).json()
    for a, b in zip(kept["results"], checked["results"], strict=True):
        assert (a["answer"], a["note"]) == (b["answer"], b["note"])
        assert [m["recall_number"] for m in a["matches"]] == [
            m["recall_number"] for m in b["matches"]
        ]


def test_nobody_can_reach_another_persons_list(client):
    owner, other = sign_in(client), sign_in(client, "other@example.com")
    path = f"/lists/{saved_id(client, owner)}"
    body = {"name": "Taken", "items": ["pencils"], "alerts": False}
    assert client.get(path, headers=other).status_code == 404
    assert client.put(path, json=body, headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.get("/account", headers=other).json()["lists"] == []
    kept = client.get(path, headers=owner).json()
    assert (kept["name"], len(kept["results"])) == ("Room 1", 1)


def test_nobody_can_hide_another_persons_match(client, connection):
    owner, other = sign_in(client), sign_in(client, "other@example.com")
    path = f"/lists/{saved_id(client, owner)}"
    new_recall(connection)
    recheck(connection)
    (match,) = connection.execute("SELECT id FROM matches WHERE seen_at IS NULL").fetchone()
    client.post(f"{path}/seen", json={"matches": [match]}, headers=other)
    assert client.get("/account", headers=owner).json()["lists"][0]["new"] == 1


def test_only_a_few_lists_can_be_saved(client):
    who = sign_in(client)
    for _ in range(watchlists.MAX_LISTS):
        assert save(client, who).status_code == 201
    assert save(client, who).status_code == 409


@pytest.mark.parametrize(
    "body",
    [{"name": "", "items": ["crib"]}, {"name": "A", "items": []},
     {"name": "A", "items": ["\x00"]}, {"name": "A", "items": ["crib"] * 1001}],
    ids=["no name", "no items", "unreadable item", "too many items"],
)
def test_bad_lists_are_refused(client, body):
    assert client.post("/lists", json=body, headers=sign_in(client)).status_code == 422


def test_a_list_is_not_saved_unchecked(client, connection):
    who = sign_in(client)
    connection.execute("DELETE FROM recalls")
    assert save(client, who).status_code == 503


def test_deleting_the_account_deletes_everything(client, connection):
    who = sign_in(client)
    saved_id(client, who)
    new_recall(connection)
    recheck(connection)
    assert outbox(connection)
    assert client.delete("/account", headers=who).status_code == 204
    assert client.get("/account", headers=who).status_code == 401
    for table in ("users", "sessions", "sign_in_links", "watchlists", "watch_items",
                  "matches", "outbox"):
        assert connection.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,), table


# New recalls


def test_a_new_recall_queues_exactly_one_alert(client, connection):
    who = sign_in(client)
    path = f"/lists/{saved_id(client, who)}"
    assert recheck(connection) == (1, 0, 0)
    assert outbox(connection) == []

    new_recall(connection)
    assert recheck(connection) == (1, 0, 1)
    assert recheck(connection) == (1, 0, 0)
    (alert,) = outbox(connection)
    assert (alert["item"], alert["recall_number"]) == ("zorbex crib", "T-9")
    assert alert["url"] == "https://example.com"
    assert "owner@example.com" not in str(alert)

    matches = client.get(path, headers=who).json()["results"][0]["matches"]
    assert [(m["recall_number"], m["new"]) for m in matches] == [("T-9", True), ("T-1", False)]
    new = [m["id"] for m in matches if m["new"]]
    client.post(f"{path}/seen", json={"matches": new}, headers=who)
    assert client.get("/account", headers=who).json()["lists"][0]["new"] == 0


def test_no_alert_is_queued_unless_asked_for(client, connection):
    who = sign_in(client)
    saved_id(client, who, alerts=False)
    new_recall(connection)
    assert recheck(connection) == (1, 0, 1)
    assert outbox(connection) == []
    assert client.get("/account", headers=who).json()["lists"][0]["new"] == 1


def test_a_match_that_comes_and_goes_is_not_new_again(client, connection):
    who = sign_in(client)
    path = f"/lists/{saved_id(client, who)}"
    connection.execute(
        """
        UPDATE recall_words SET words = ''
        WHERE recall_id = (SELECT id FROM recalls WHERE recall_number = 'T-1')
        """
    )
    recheck(connection)
    assert client.get(path, headers=who).json()["results"][0]["answer"] == "No match found"
    index_words(connection)
    assert recheck(connection) == (1, 0, 0)
    assert client.get(path, headers=who).json()["results"][0]["answer"] == "Check this"
    assert outbox(connection) == []


def test_a_recall_beyond_the_best_five_is_still_noticed(client, connection):
    for number in range(8):
        add_recall(connection, f"M-{number}", "Zorbex Recalls Cribs", "Zorbex Cribs", ["zorbex"])
    index_words(connection)
    who = sign_in(client)
    path = f"/lists/{saved_id(client, who)}"
    assert len(client.get(path, headers=who).json()["results"][0]["matches"]) == 5
    add_recall(connection, "LAST", "Zorbex Recalls Cribs", "Zorbex Cribs", ["zorbex"])
    # The oldest of nine equal matches, so it ranks last.
    connection.execute("UPDATE recalls SET recall_date = '2001-01-01' WHERE recall_number = 'LAST'")
    index_words(connection)
    recheck(connection)
    (alert,) = outbox(connection)
    assert alert["recall_number"] == "LAST"
    matches = client.get(path, headers=who).json()["results"][0]["matches"]
    assert "LAST" in [m["recall_number"] for m in matches]


def test_editing_keeps_what_was_already_known(client, connection):
    who = sign_in(client)
    path = f"/lists/{saved_id(client, who, items=['zorbex crib', 'pencils'])}"
    new_recall(connection)
    recheck(connection)
    body = {"name": "Room 2", "items": ["kwopel pizza", "zorbex crib"], "alerts": True}
    assert client.put(path, json=body, headers=who).status_code == 204
    found = client.get(path, headers=who).json()
    assert found["name"] == "Room 2"
    assert [r["item"] for r in found["results"]] == ["kwopel pizza", "zorbex crib"]
    # Matches for the added item were seen on saving. The unread one is still new.
    assert [[m["new"] for m in r["matches"]] for r in found["results"]] == [
        [False],
        [True, False],
    ]
    assert len(outbox(connection)) == 1


def test_missing_recall_data_does_not_clear_the_matches(client, connection):
    saved_id(client, sign_in(client))
    connection.execute("DELETE FROM recall_words")
    with pytest.raises(SystemExit):
        recheck(connection)
    assert connection.execute("SELECT bool_and(current) FROM matches").fetchone() == (True,)


def test_one_bad_list_does_not_stop_the_others(client, connection, monkeypatch, capsys):
    who = sign_in(client)
    saved_id(client, who, items=["pencils"])
    saved_id(client, who)
    new_recall(connection)
    real = watchlists.check_item

    def fails_on_pencils(connection, text, limit):
        if text == "pencils":
            raise ValueError(text)
        return real(connection, text, limit)

    monkeypatch.setattr(watchlists, "check_item", fails_on_pencils)
    assert recheck(connection) == (1, 1, 1)
    # The job's log is public.
    printed = capsys.readouterr()
    assert "pencils" not in printed.out + printed.err


def test_old_sign_ins_are_removed(client, connection):
    sign_in(client)
    connection.execute("UPDATE sessions SET expires_at = now() - interval '1 minute'")
    connection.execute("UPDATE sign_in_links SET created_at = now() - interval '2 days'")
    accounts.remove_expired(connection)
    assert connection.execute(
        "SELECT (SELECT count(*) FROM sessions), (SELECT count(*) FROM sign_in_links)"
    ).fetchone() == (0, 0)
