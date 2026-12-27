"""Download recall feeds. Each function returns the response body untouched."""

from datetime import date

import httpx

CPSC_URL = "https://www.saferproducts.gov/RestWebServices/Recall"
FSIS_URL = "https://www.fsis.usda.gov/fsis/api/recall/v/1"
NHTSA_URL = "https://api.nhtsa.gov/recalls/recallsByVehicle"
FDA_RSS_URL = (
    "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/recalls/rss.xml"
)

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


def fetch_nhtsa(client: httpx.Client, make: str, model: str, year: int) -> bytes:
    return _get(client, NHTSA_URL, make=make, model=model, modelYear=str(year))
