from datetime import date

import pytest

from shelfrecall_fetchers.fda import parse_row, split_brands


def row(**changes):
    cells = {
        "date": '<time datetime="2026-12-24T05:00:00Z">12/24/2026</time>\n',
        "brand": '<a href="/safety/recalls/zorbex-recalls-relish">Zorbex</a>',
        "product": "Pear &amp; Apple Sauce",
        "kind": "Food &amp; Beverages, Allergens",
        "reason": "Undeclared milk",
        "company": "Kwopel Foods, LLC",
    }
    return [*(cells | changes).values(), "", ""]


def test_parse_row():
    recall = parse_row(row())
    assert recall.recall_date == date(2026, 12, 24)
    assert recall.recall_number == "zorbex-recalls-relish"
    assert recall.url == "https://www.fda.gov/safety/recalls/zorbex-recalls-relish"
    assert recall.title == "Zorbex Pear & Apple Sauce (Undeclared milk)"
    assert recall.products[0].name == "Pear & Apple Sauce"
    assert recall.makers == ["Zorbex", "Kwopel Foods, LLC"]


def test_a_brand_already_in_the_product_is_not_repeated():
    assert parse_row(row(product="ZORBEX Sauce", reason="")).title == "ZORBEX Sauce"


def test_a_row_without_a_link_is_skipped():
    assert parse_row(row(brand="Zorbex")) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Don Pancho, HEB, Trader Joe’s", ["Don Pancho", "HEB", "Trader Joe’s"]),
        ("Freshness Guaranteed and more", ["Freshness Guaranteed"]),
        ("Higher Harvest by H-E-B", ["Higher Harvest", "H-E-B"]),
        ("Aldi brand Casa Mamita", ["Aldi Casa Mamita"]),
        ("Multiple brand names", []),
        ("No Brand", []),
    ],
)
def test_split_brands(text, expected):
    assert split_brands(text) == expected
