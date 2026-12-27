import pytest

from shelfrecall_fetchers.brands import find_brands, find_common_words, normalize

COMMON = {"old", "navy", "drop", "side", "cribs", "shirts", "black", "heaters"}


def test_words_used_in_lowercase_are_common():
    texts = ["The crib by Zorbex.", "This crib broke.", "Zorbex crib"]
    assert find_common_words(texts) == {"crib"}


@pytest.mark.parametrize(
    ("title", "names", "expected"),
    [
        ("Zorbex Recalls Cribs Due to Fall Hazard", [], {"zorbex"}),
        ("Old Navy Recalls Shirts", ["Shirts"], {"old navy"}),
        ("Cribs Recalled by Zorbex Inc. Due to Fall Hazard", [], {"zorbex"}),
        ("Cribs Recalled Due to Fall Hazard", ["Zorbex Drop Side Cribs"], {"zorbex"}),
        ("Old Navy Products Recalls Cribs", [], {"old navy", "products"}),
        ("Deaths Prompt Old Navy to Recall Cribs", [], {"old navy"}),
        ("CPSC, Old Navy Announce Recall of Shirts", [], {"old navy"}),
    ],
)
def test_find_brands(title, names, expected):
    common = COMMON | {"of", "by", "deaths", "prompt", "to"}
    assert find_brands(title, names, common) == expected


def test_normalize():
    assert normalize("Black & Decker® Kid's") == "black decker kids"
