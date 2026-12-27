import pytest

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
        ("wooden crib", Answer.NONE),
        ("high chair 255", Answer.NONE),
        ("box of pencils", Answer.NONE),
        ("", Answer.NONE),
    ],
)
def test_answers(connection, item, expected):
    assert check_item(connection, item).answer == expected


def test_vague_items_get_a_hint(connection):
    assert "brand" in check_item(connection, "wooden crib").note
    assert "kind of product" in check_item(connection, "zorbex").note
    assert check_item(connection, "zorbex heater").note == ""


def test_match_links_to_the_notice_and_gives_reasons(connection):
    match = check_item(connection, "zorbex crib").matches[0]
    assert match.url == "https://example.com"
    assert "Same brand: zorbex" in match.reasons
