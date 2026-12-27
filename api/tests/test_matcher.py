import pytest

from shelfrecall_api import matcher
from shelfrecall_api.matcher import Answer, check_item


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        ("toy 0 12345 67890 5", Answer.LIKELY),
        ("zorbex crib zx1005", Answer.LIKELY),
        ("zorbex crib ZX 1005", Answer.LIKELY),
        ("wooden crib zx-1005", Answer.LIKELY),
        ("zorbex qt77b", Answer.LIKELY),
        ("bright home high chair 255", Answer.LIKELY),
        ("zorbex crib", Answer.CHECK),
        ("zorbx crib", Answer.CHECK),
        ("bright home chair", Answer.CHECK),
        # A different model may just be missing from the notice text.
        ("zorbex crib zx-9999", Answer.CHECK),
        ("zorbex heater", Answer.NONE),
        ("zorbex crib ZX-1005", Answer.LIKELY),
        ("zorbex crib case", Answer.NONE),
        ("box of pencils", Answer.NONE),
        ("", Answer.NONE),
    ],
)
def test_answers(connection, item, expected):
    assert check_item(connection, item).answer == expected


def test_without_a_brand_only_a_specific_description_is_flagged(connection, monkeypatch):
    assert check_item(connection, "wooden crib").answer == Answer.CHECK
    # In real data dozens of notices fit "wooden crib". Pretend one is too many.
    monkeypatch.setattr(matcher, "MAX_WITHOUT_BRAND", 0)
    vague = check_item(connection, "wooden crib")
    assert vague.answer == Answer.NONE
    assert "brand" in vague.note
    # A short number on its own is no better.
    assert check_item(connection, "high chair 255").answer == Answer.NONE


def test_vague_items_get_a_hint(connection):
    assert "kind of product" in check_item(connection, "zorbex").note
    assert check_item(connection, "zorbex heater").note == ""


def test_match_links_to_the_notice_and_gives_reasons(connection):
    match = check_item(connection, "zorbex crib").matches[0]
    assert match.url == "https://example.com"
    assert "Same brand: zorbex" in match.reasons
