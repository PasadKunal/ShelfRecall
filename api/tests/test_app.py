import pytest
from fastapi.testclient import TestClient

from shelfrecall_api import app as app_module
from shelfrecall_api.app import (
    CHECKS_PER_MINUTE,
    MAX_ITEMS,
    app,
)
from shelfrecall_api.deps import MAX_ITEM_LENGTH, get_connection
from shelfrecall_api.limits import RateLimiter


@pytest.fixture
def client(connection, monkeypatch):
    monkeypatch.delenv("SITE_KEY", raising=False)
    monkeypatch.setattr(app_module, "limiter", RateLimiter(CHECKS_PER_MINUTE, 60))
    app.dependency_overrides[get_connection] = lambda: connection
    # Not used as a context manager, so the real connection pool never opens.
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_check_keeps_the_order_and_links_to_the_notice(client):
    response = client.post("/check", json={"items": ["zorbex crib", "box of pencils"]})
    assert response.status_code == 200
    body = response.json()
    assert [r["answer"] for r in body["results"]] == ["Check this", "Need more detail"]
    assert body["results"][0]["matches"][0]["url"] == "https://example.com"


def test_check_says_what_was_covered_and_never_promises_safety(client):
    body = client.post("/check", json={"items": ["pencils"]}).json()
    assert body["sources"][0]["source"] == "cpsc"
    assert body["sources"][0]["last_updated"]
    assert "does not mean a product is safe" in body["notice"]


@pytest.mark.parametrize(
    "items",
    [[], ["  "], ["x" * (MAX_ITEM_LENGTH + 1)], ["crib"] * (MAX_ITEMS + 1)],
    ids=["no items", "blank item", "long item", "too many items"],
)
def test_bad_lists_are_rejected(client, items):
    assert client.post("/check", json={"items": items}).status_code == 422


def test_odd_characters_do_not_break_it(client):
    items = ["crib\x00", "100% 'crib'; --", "婴儿床", "🍼"]
    assert client.post("/check", json={"items": items}).status_code == 200


def test_empty_database_is_an_error_not_a_clean_result(client, connection):
    connection.execute("DELETE FROM recalls")
    assert client.post("/check", json={"items": ["zorbex crib"]}).status_code == 503


def test_sources(client):
    sources = client.get("/sources").json()
    assert [(source["source"], source["recalls"]) for source in sources] == [("cpsc", 3), ("fsis", 1)]


def check(client, **headers):
    return client.post("/check", json={"items": ["crib"]}, headers=headers).status_code


def test_too_many_lists_are_refused(client):
    assert [check(client) for _ in range(CHECKS_PER_MINUTE)] == [200] * CHECKS_PER_MINUTE
    assert check(client) == 429


def test_with_a_site_key_only_the_website_gets_in(client, monkeypatch):
    monkeypatch.setenv("SITE_KEY", "secret")
    assert check(client) == 403
    assert check(client, **{"X-Site-Key": "wrong"}) == 403
    for _ in range(CHECKS_PER_MINUTE):
        assert check(client, **{"X-Site-Key": "secret", "X-Visitor": "1.1.1.1"}) == 200
    assert check(client, **{"X-Site-Key": "secret", "X-Visitor": "1.1.1.1"}) == 429
    assert check(client, **{"X-Site-Key": "secret", "X-Visitor": "2.2.2.2"}) == 200


def test_health_needs_no_database(client):
    def no_database():
        raise AssertionError("health should not open a connection")

    app.dependency_overrides[get_connection] = no_database
    assert client.get("/health").json() == {"status": "ok"}
