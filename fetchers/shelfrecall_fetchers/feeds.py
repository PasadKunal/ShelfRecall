"""Download recall feeds. Each function returns the response body untouched."""

import time
from collections.abc import Iterator
from datetime import date

import httpx

CPSC_URL = "https://www.saferproducts.gov/RestWebServices/Recall"
FSIS_URL = "https://www.fsis.usda.gov/fsis/api/recall/v/1"
# Every recall NHTSA has, in two files that are renewed daily.
NHTSA_FILES = [
    "https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_POST_2010.zip",
    "https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_PRE_2010.zip",
]
NHTSA_URL = "https://api.nhtsa.gov/recalls/recallsByVehicle"
FDA_RSS_URL = (
    "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/recalls/rss.xml"
)

# The table on FDA's public recall page. This is where the page itself gets its rows.
FDA_TABLE_URL = "https://www.fda.gov/datatables/views/ajax"
FDA_TABLE = {
    "_drupal_ajax": "1",
    "_wrapper_format": "drupal_ajax",
    "pager_element": "0",
    "view_args": "",
    "view_base_path": "safety/recalls-market-withdrawals-safety-alerts/datatables-data",
    "view_display_id": "recall_datatable_block_1",
    "view_name": "recall_solr_index",
    "view_path": "/safety/recalls-market-withdrawals-safety-alerts",
}
FDA_PAGE_SIZE = 100
# Asked for in fda.gov/robots.txt.
FDA_SECONDS_BETWEEN_REQUESTS = 30

USER_AGENT = "ShelfRecall/0.1 (recall lookup)"


def make_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT}, timeout=90, follow_redirects=True
    )


def _get(client: httpx.Client, url: str, **params: str) -> bytes:
    response = client.get(url, params=params or None)
    response.raise_for_status()
    return response.content


def fetch_cpsc(client: httpx.Client, since: date) -> bytes:
    return _get(client, CPSC_URL, format="json", RecallDateStart=since.isoformat())


def fetch_fsis(client: httpx.Client) -> bytes:
    return _get(client, FSIS_URL)


def fetch_fda(client: httpx.Client) -> bytes:
    return _get(client, FDA_RSS_URL)


def fetch_fda_pages(client: httpx.Client) -> Iterator[bytes]:
    """Yield the table 100 rows at a time, newest first. Stop early if you can."""
    for number in range(100):
        if number:
            time.sleep(FDA_SECONDS_BETWEEN_REQUESTS)
        start = str(number * FDA_PAGE_SIZE)
        yield _get(
            client, FDA_TABLE_URL, **FDA_TABLE,
            draw="1", start=start, length=str(FDA_PAGE_SIZE),
        )


def fetch_nhtsa_files(client: httpx.Client) -> list[bytes]:
    return [_get(client, url) for url in NHTSA_FILES]


def fetch_nhtsa(client: httpx.Client, make: str, model: str, year: int) -> bytes:
    return _get(client, NHTSA_URL, make=make, model=model, modelYear=str(year))
