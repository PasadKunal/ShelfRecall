import pytest
from fastapi.testclient import TestClient

from shelfrecall_api.app import MAX_ITEM_LENGTH, MAX_ITEMS, app, get_connection


@pytest.fixture
def client(connection):
    app.dependency_overrides[get_connection] = lambda: connection
    # Not used as a context manager, so the real connection pool never opens.
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_check_keeps_the_order_and_links_to_the_notice(client):
    response = client.post("/check", json={"items": ["zorbex crib", "box of pencils"]})
    assert response.status_code == 200
    body = response.json()
    assert [r["answer"] for r in body["results"]] == ["Check this", "No match found"]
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
    assert client.get("/sources").json()[0]["recalls"] == 2
