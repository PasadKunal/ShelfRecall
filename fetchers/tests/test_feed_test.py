import json

from shelfrecall_fetchers.feed_test import profile_cpsc, profile_fda


def recall(**changes):
    base = {
        "Description": "A plain wooden crib.",
        "ProductUPCs": [],
        "Products": [{"Name": "Crib", "Model": ""}],
        "Manufacturers": [],
        "RecallDate": "2026-12-01T00:00:00",
        "URL": "https://example.com/recall",
    }
    return base | changes


def test_profile_cpsc_separates_fields_from_text():
    body = json.dumps(
        [recall(), recall(Description="Cribs, model number CR-100.")]
    ).encode()
    counts = profile_cpsc(body)
    assert counts["records"] == 2
    assert counts["model field"] == 0
    assert counts["model in text"] == 1
    assert counts["product name"] == 2


def test_profile_fda_counts_empty_tags_as_missing():
    body = b"<rss><channel><item><title>A</title><link/></item></channel></rss>"
    counts = profile_fda(body)
    assert counts["records"] == 1
    assert counts["title"] == 1
    assert counts["link"] == 0
