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


def test_without_a_brand_three_product_words_have_to_agree(connection):
    assert check_item(connection, "folding stroller fan").answer == Answer.CHECK
    two_words = check_item(connection, "stroller fan")
    assert two_words.answer == Answer.NONE
    assert "brand" in two_words.note
    # Material and short numbers don't count as product words.
    assert check_item(connection, "wooden crib").answer == Answer.NONE
    assert check_item(connection, "high chair 255").answer == Answer.NONE


def test_without_a_brand_a_line_that_fits_many_notices_is_too_vague(connection, monkeypatch):
    monkeypatch.setattr(matcher, "MAX_WITHOUT_BRAND", 0)
    vague = check_item(connection, "folding stroller fan")
    assert vague.answer == Answer.NONE
    assert "brand" in vague.note


def test_vague_items_get_a_hint(connection):
    assert "kind of product" in check_item(connection, "zorbex").note
    assert check_item(connection, "zorbex heater").note == ""


def test_match_links_to_the_notice_and_gives_reasons(connection):
    match = check_item(connection, "zorbex crib").matches[0]
    assert match.url == "https://example.com"
    assert "Same brand: zorbex" in match.reasons


def test_advice_fits_the_kind_of_product(connection):
    assert "lot code" in " ".join(check_item(connection, "kwopel pizza").matches[0].reasons)
    assert "model number" in " ".join(check_item(connection, "zorbex crib").matches[0].reasons)
