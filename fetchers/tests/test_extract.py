import pytest

from shelfrecall_fetchers.extract import extract_models, extract_upcs


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Digital timers, Model 52-3200, in white.", ["52-3200"]),
        ("sold under model numbers P100, P160 and P230.", ["P100", "P160", "P230"]),
        ("rocking chairs model number: RC-01, SKU: CZ-001FN.", ["RC-01", "CZ-001FN"]),
        ("hoses (item number 75183).", ["75183"]),
        ("The model number is AB123.", ["AB123"]),
        ("washers with model number “HWT12P”.", ["HWT12P"]),
        ("The model number is printed on the label.", []),
        ("The 80-tooth model blade is silver.", []),
        ("This covers model year 2024 units.", []),
        ("This covers model 2024 units.", []),
    ],
)
def test_extract_models(text, expected):
    assert extract_models(text) == expected


def test_extract_upcs_strips_spaces():
    assert extract_upcs("UPC code 0 12345 67890 5 on the box") == ["012345678905"]


def test_extract_upcs_ignores_unlabelled_numbers():
    assert extract_upcs("Call 800-555-0100 or see 012345678905") == []
