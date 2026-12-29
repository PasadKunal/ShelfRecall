import pytest
from conftest import add_recall, index_words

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
        ("box of pencils", Answer.DETAIL),
        ("", Answer.DETAIL),
    ],
)
def test_answers(connection, item, expected):
    assert check_item(connection, item).answer == expected


def test_without_a_brand_three_product_words_have_to_agree(connection):
    assert check_item(connection, "folding stroller fan").answer == Answer.CHECK
    two_words = check_item(connection, "stroller fan")
    assert two_words.answer == Answer.DETAIL
    assert "brand" in two_words.note
    # Material and short numbers don't count as product words.
    assert check_item(connection, "wooden crib").answer == Answer.DETAIL
    assert check_item(connection, "high chair 255").answer == Answer.DETAIL


def test_without_a_brand_a_line_that_fits_many_notices_is_too_vague(connection, monkeypatch):
    monkeypatch.setattr(matcher, "MAX_WITHOUT_BRAND", 0)
    vague = check_item(connection, "folding stroller fan")
    assert vague.answer == Answer.DETAIL
    assert "brand" in vague.note


def test_vague_items_get_a_hint(connection):
    assert "kind of product" in check_item(connection, "zorbex").note
    assert "Add the brand" in check_item(connection, "toothpaste").note
    assert check_item(connection, "zorbex heater").note == ""


def test_match_links_to_the_notice_and_gives_reasons(connection):
    match = check_item(connection, "zorbex crib").matches[0]
    assert match.url == "https://example.com"
    assert "Same brand: zorbex" in match.reasons


def test_advice_fits_the_kind_of_product(connection):
    assert "lot code" in " ".join(check_item(connection, "kwopel pizza").matches[0].reasons)
    assert "model number" in " ".join(check_item(connection, "zorbex crib").matches[0].reasons)


def test_a_typo_goes_to_the_closest_brand_whatever_the_query_plan(connection):
    for brand in ("zorbexx", "zorbez", "zorbax"):
        connection.execute(
            "INSERT INTO recall_brands SELECT id, %s FROM recalls WHERE recall_number = 'T-2'",
            (brand,),
        )
    answers = []
    for setting in ("on", "off"):
        connection.execute(f"SET LOCAL enable_hashagg = {setting}")
        answers.append(check_item(connection, "zorbexq crib"))
    assert answers[0] == answers[1]
    assert answers[0].matches[0].recall_number == "T-1"


def test_a_word_used_in_notices_is_not_a_typo(connection):
    connection.execute("INSERT INTO word_counts VALUES ('shake', 2)")
    connection.execute("INSERT INTO recall_brands SELECT id, 'snakes' FROM recalls LIMIT 1")
    assert "snakes" not in matcher._read_line(connection, "frozen shakes").brands


def test_a_brand_with_a_number_in_it_is_not_a_model(connection):
    add_recall(
        connection, "T-9", "Zorb 1st Recalls Gates", "Gates", ["zorb 1st"], text="Zorb 1st gates."
    )
    index_words(connection)
    assert "ZORB1ST" not in matcher._read_line(connection, "zorb 1st gates").models
    assert check_item(connection, "zorb 1st gates").answer != Answer.LIKELY


def test_words_every_car_seat_shares_do_not_point_to_one(connection):
    add_recall(
        connection,
        "T-10",
        "Zorbex car seats: Trundle 22-999",
        "Trundle Convertible Child car seat",
        ["zorbex"],
        models=["22-999"],
        source="nhtsa",
    )
    index_words(connection)
    assert check_item(connection, "convertible car seat").answer == Answer.DETAIL
    assert check_item(connection, "trundle car seat").answer == Answer.CHECK
    assert check_item(connection, "car seat 22-999").answer == Answer.LIKELY


def test_a_brand_and_a_small_number_are_not_a_brand_and_a_model(connection):
    add_recall(connection, "T-11", "Gex Recalls Pedals", "Bike Pedals", ["gex"], text="Sold as Gex 2")
    index_words(connection)
    assert check_item(connection, "gex 2 pedals").answer == Answer.CHECK


def test_no_match_found_means_the_item_could_be_checked(connection):
    for text in ("pencils", "zorbex", "wooden crib"):
        vague = check_item(connection, text)
        assert vague.answer is Answer.DETAIL and vague.note, text
    for text in ("zorbex heater", "zorbex crib case"):
        clear = check_item(connection, text)
        assert clear.answer is Answer.NONE and not clear.note, text


def test_an_ordinary_word_that_is_also_a_brand_is_not_a_brand(connection):
    add_recall(connection, "O-1", "Heater Recalls Fans", "Fans", ["heater"])
    for number in range(12):
        add_recall(connection, f"O-{number + 2}", "Kwix Recalls Heaters", "Heater", ["kwix"])
    index_words(connection)
    assert check_item(connection, "folding heater").answer is Answer.DETAIL
    connection.execute("INSERT INTO common_words VALUES ('kwix')")
    assert check_item(connection, "kwix pizza").answer is Answer.NONE


def test_a_typo_in_an_ordinary_word_is_corrected(connection):
    assert check_item(connection, "zorbex woodden cribs").answer is Answer.CHECK
    add_recall(connection, "Y-1", "Zorbex Recalls Heaters", "Heater", ["zorbex"])
    connection.execute("INSERT INTO common_words VALUES ('heaters')")
    index_words(connection)
    assert check_item(connection, "zorbex heatters").answer is Answer.CHECK


def test_a_short_unknown_word_is_not_corrected(connection):
    # One letter from "chair", but it could be a name.
    result = check_item(connection, "bright home chaer")
    assert result.answer is not Answer.CHECK


def described(connection, text, source="cpsc"):
    add_recall(
        connection, "D-1", "Girls Jackets Recalled", "Hooded Fleece Jackets", ["importco"],
        text=text, source=source,
    )
    for word in ("hooded", "fleece", "jacket", "jackets", "plum", "tree", "road"):
        connection.execute("INSERT INTO common_words VALUES (%s) ON CONFLICT DO NOTHING", (word,))
    index_words(connection)
    # The real index also holds the start of the description, with a lower weight.
    connection.execute(
        """
        UPDATE recall_words SET words = words || to_tsvector('english', description)
        FROM recalls WHERE id = recall_id AND recall_number = 'D-1'
        """
    )


def test_a_brand_named_only_in_the_text_counts(connection):
    described(connection, "The jackets were sold under the Plum Tree brand name.")
    result = check_item(connection, "plum tree hooded jacket")
    assert result.answer is Answer.CHECK
    assert result.matches[0].reasons[0] == "Same brand: plum tree"
    # One product word isn't enough when the brand is only mentioned.
    assert check_item(connection, "plum tree jacket").answer is not Answer.CHECK


def test_capitals_alone_do_not_make_a_brand(connection):
    described(connection, "The jackets have a Plum Tree print.")
    assert check_item(connection, "plum tree hooded jacket").answer is not Answer.CHECK


def named(connection, title, text="", brands=("quorvo",)):
    add_recall(connection, "T-9", title, title, brands, text=text)
    ordinary = """juice extractor juicer mini fridge minifridge bike bicycle bell
        flashing glowing gloves box"""
    for word in ordinary.split():
        connection.execute("INSERT INTO common_words VALUES (%s) ON CONFLICT DO NOTHING", (word,))
    index_words(connection)
    connection.execute(
        """
        UPDATE recall_words SET words = words || to_tsvector('english', description)
        FROM recalls WHERE id = recall_id AND recall_number = 'T-9'
        """
    )


@pytest.mark.parametrize(
    ("title", "item"),
    [
        ("Quorvo Juice Extractors", "quorvo juicer"),
        ("Quorvo Minifridges", "quorvo mini fridge"),
        ("Quorvo Mini Fridge", "quorvo minifridge"),
    ],
)
def test_other_names_for_a_product_are_found(connection, title, item):
    named(connection, title)
    assert check_item(connection, item).matches[0].recall_number == "T-9"


def test_the_notice_has_to_be_about_the_main_word(connection):
    named(connection, "Quorvo Bicycles")
    assert check_item(connection, "quorvo bike").answer == Answer.CHECK
    assert check_item(connection, "quorvo bike with bell").answer == Answer.CHECK
    assert check_item(connection, "quorvo bike bell").answer == Answer.NONE


def test_without_a_brand_one_word_can_come_from_the_text(connection):
    named(connection, "Glowing Gloves", "Gloves with flashing lights in a box.", brands=())
    assert check_item(connection, "flashing glowing gloves").answer == Answer.CHECK
    # The notice mentions a box, but it isn't about one.
    assert check_item(connection, "flashing glowing box").answer != Answer.CHECK
