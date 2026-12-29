import pytest

from shelfrecall_fetchers.brands import (
    find_brands,
    find_common_words,
    find_named_brands,
    normalize,
    rebuild_words,
)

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
        ("Old Navy Products Recalls Cribs", [], {"old navy"}),
        ("Zorbex Recalls LED Christmas Cribs", [], {"zorbex"}),
        ("Deaths Prompt Old Navy to Recall Cribs", [], {"old navy"}),
        ("CPSC, Old Navy Announce Recall of Shirts", [], {"old navy"}),
    ],
)
def test_find_brands(title, names, expected):
    common = COMMON | {"of", "by", "deaths", "prompt", "to"}
    assert find_brands(title, names, common) == expected


def test_normalize():
    assert normalize("Black & Decker® Kid's") == "black decker kids"


def test_notice_words_leave_out_the_hazard(connection):
    connection.execute("DELETE FROM recalls")
    (recall_id,) = connection.execute(
        """
        INSERT INTO recalls (source, recall_number, title, recall_date, url)
        VALUES ('cpsc', 'TEST-W', 'Zorbex Recalls Cribs Due to Fire Hazard',
                '2026-01-01', 'https://example.com')
        RETURNING id
        """
    ).fetchone()
    connection.execute(
        "INSERT INTO recalled_products (recall_id, name) VALUES (%s, 'Oak Cribs')",
        (recall_id,),
    )
    rebuild_words(connection)
    counts = dict(connection.execute("SELECT word, notices FROM word_counts"))
    assert counts == {"zorbex": 1, "recal": 1, "crib": 1, "oak": 1} or counts == {
        "zorbex": 1, "recall": 1, "crib": 1, "oak": 1
    }


def test_makers_named_by_the_source_are_brands():
    makers = ["Zorbex Meats, Inc."]
    assert "zorbex meats" in find_brands("Ohio Firm Recalls Cribs", [], COMMON, makers)
    assert "ohio firm" not in find_brands("Ohio Firm Recalls Cribs", [], COMMON, makers)


def test_food_words_on_usda_labels_are_not_brands():
    names = ["ZORBEX ITALIAN VIENNA SAUSAGE"]
    title = "Zorbex Recalls Sausage That May Be Contaminated With Listeria"
    assert find_brands(title, names, {"sausage"}, food=True) == {"zorbex"}
    assert "vienna" in find_brands(title, names, {"sausage"})


def test_brands_named_by_the_source_keep_only_telling_words():
    makers = ["Old Navy", "Zorbex Distribution, Inc."]
    assert find_named_brands(makers, COMMON) == {"old navy", "zorbex distribution", "zorbex"}


def test_the_at_the_start_of_a_name_can_be_left_out():
    names = find_brands("The Plum Place Recalls Rompers", [], {"plum", "place", "rompers"})
    assert {"the plum place", "plum place"} <= names
    assert "gap" not in find_brands("The Gap Recalls Rompers", [], {"gap", "rompers"})
