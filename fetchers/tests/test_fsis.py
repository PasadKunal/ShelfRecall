from datetime import date

import pytest

from shelfrecall_fetchers.fsis import is_english, parse_recall, product_name
from shelfrecall_fetchers.recall import Product


def raw_recall(**changes):
    base = {
        "langcode": "English",
        "field_title": "Zorbex Meats Recalls Pizza Due to Possible Contamination",
        "field_recall_number": "099-2026",
        "field_recall_date": "2026-12-01",
        "field_recall_url": "http://www.fsis.usda.gov/recalls-alerts/zorbex",
        "field_recall_reason": ["Misbranding", "Unreported Allergens"],
        "field_establishment": ["Zorbex Meats, Inc."],
        "field_product_items": [
            "\n• 31-oz. boxes containing “ZORBEX PEPPERONI PIZZA” with UPC “0-12345-67890-5,” "
            "lot code “1ABB”"
        ],
        "field_summary": "<p>WASHINGTON &ndash; Zorbex Meats is recalling pizza.</p>",
    }
    return base | changes


def test_parse_recall():
    recall = parse_recall(raw_recall())
    assert recall.source == "fsis"
    assert recall.recall_date == date(2026, 12, 1)
    assert recall.url == "https://www.fsis.usda.gov/recalls-alerts/zorbex"
    assert recall.products == [Product("ZORBEX PEPPERONI PIZZA", "")]
    assert recall.upcs == ["012345678905"]
    assert recall.makers == ["Zorbex Meats, Inc."]
    assert recall.models == []
    assert "Zorbex Meats is recalling pizza." in recall.description


def test_products_come_from_the_first_list_when_the_field_is_empty():
    summary = (
        "<ul><li>10-lb. boxes of “ZORBEX HAM”</li><li>5-lb. bags of “ZORBEX BACON”</li></ul>"
        "<ul><li>Cook to 165 degrees</li></ul>"
    )
    recall = parse_recall(raw_recall(field_product_items=[], field_summary=summary))
    assert [product.name for product in recall.products] == ["ZORBEX HAM", "ZORBEX BACON"]


def test_title_stands_in_when_the_products_are_in_a_separate_file():
    recall = parse_recall(raw_recall(field_product_items=[]))
    assert [product.name for product in recall.products] == [recall.title]


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        ("6-lb. cases of “Zorbex Ham” with a lot code of “72505”", "Zorbex Ham"),
        ("Fresh ground beef with best by dates of 1/2/26", "Fresh ground beef"),
        ('4-oz. packages containing "ZORBEX JERKY, ORIGINAL", and bearing', "ZORBEX JERKY, ORIGINAL"),
        ("ZORBEX PORK & VEGETABLE DUMPLINGS", "ZORBEX PORK & VEGETABLE DUMPLINGS"),
    ],
)
def test_product_name_leaves_out_dates_and_codes(item, expected):
    assert product_name(item) == expected


def test_only_english_notices_are_used():
    assert is_english(raw_recall())
    assert not is_english(raw_recall(langcode="Spanish"))
