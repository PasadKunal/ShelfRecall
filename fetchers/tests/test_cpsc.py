from datetime import date

import pytest

from shelfrecall_fetchers.cpsc import clean_url, parse_recall
from shelfrecall_fetchers.recall import Product, clean_text


def raw_recall(**changes):
    base = {
        "RecallNumber": "99001",
        "Title": "Example Co. Recalls Wooden Cribs",
        "Description": "Cribs with model number CR-100.",
        "RecallDate": "2026-12-01T00:00:00",
        "URL": "https://example.com/recall",
        "Hazards": [{"Name": "Fall hazard."}],
        "Remedies": [],
        "ProductUPCs": [],
        "Products": [{"Name": "Wooden Cribs", "Type": "Cribs"}],
    }
    return base | changes


def test_parse_recall():
    recall = parse_recall(raw_recall())
    assert recall.recall_date == date(2026, 12, 1)
    assert recall.models == ["CR-100"]
    assert recall.products == [Product("Wooden Cribs", "Cribs")]
    assert recall.remedy == ""


def test_blank_and_repeated_products_are_dropped():
    names = ["", "Crib", "Crib ", "Bassinet"]
    products = [{"Name": name, "Type": ""} for name in names]
    recall = parse_recall(raw_recall(Products=products))
    assert [product.name for product in recall.products] == ["Crib", "Bassinet"]


@pytest.mark.parametrize("products", [[], [{"Name": "", "Type": ""}]])
def test_title_stands_in_when_no_product_is_named(products):
    recall = parse_recall(raw_recall(Products=products))
    assert recall.products == [Product("Example Co. Recalls Wooden Cribs", "")]


def test_barcodes_from_field_and_text_are_merged():
    recall = parse_recall(
        raw_recall(
            Description="UPC 012345678905 is on the box.",
            ProductUPCs=[{"UPC": "0-12345-67890-5"}, {"UPC": "n/a"}],
        )
    )
    assert recall.upcs == ["012345678905"]


def test_missing_description():
    assert parse_recall(raw_recall(Description=None)).description == ""


def test_clean_text():
    assert clean_text(" Pots <b>&amp;</b>\n pans\xa0") == "Pots & pans"


@pytest.mark.parametrize(
    "broken",
    ["https:/www.cpsc.gov/a", "hhttps://www.cpsc.gov/a", "https://www.cpsc.gov/a"],
)
def test_clean_url(broken):
    assert clean_url(broken) == "https://www.cpsc.gov/a"
