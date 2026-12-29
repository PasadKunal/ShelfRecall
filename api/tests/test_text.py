import pytest

from shelfrecall_api.text import barcodes, is_typo, model_codes, other_names, stem


@pytest.mark.parametrize(
    ("typed", "real", "expected"),
    [
        ("grako", "graco", True),
        ("garco", "graco", True),
        ("gracco", "graco", True),
        ("grac", "graco", False),
        ("graco", "graco", False),
        ("gucci", "graco", False),
        ("evenflow", "evenflo", True),
        ("bats", "cats", False),
    ],
)
def test_is_typo(typed, real, expected):
    assert is_typo(typed, real) is expected


def test_model_codes_join_split_codes_and_skip_measurements():
    assert model_codes("crib CR 100 28in 2019") == {"CR100", "100", "CRIB"} - {"CRIB"}


def test_model_codes_ignore_punctuation():
    assert "ZL2672112" in model_codes("blinds zl-26721-12")


def test_three_in_one_is_not_a_model():
    assert model_codes("booster 3-in-1") == set()


def test_barcodes():
    assert barcodes("toy 0-12345-67890-5") == ["12345678905"]
    assert barcodes("crib model 510830") == []


@pytest.mark.parametrize(
    ("word", "expected"),
    [("cribs", "crib"), ("batteries", "battery"), ("dress", "dress"), ("couch", "sofa")],
)
def test_stem(word, expected):
    assert stem(word) == expected


def test_other_names_for_the_same_thing():
    assert "rc" in other_names(["remote", "controlled", "car"])["remote"]
    assert "remote control" in other_names(["rc", "car"])["rc"]
    assert "minifridge" in other_names(["mini", "fridge"])["mini"]
    assert "lawn mower" in other_names(["lawnmower"])["lawnmower"]
