"""Check whether each recall feed can be downloaded and how complete it is.

Usage: python -m shelfrecall_fetchers.feed_test --days 90 [--save ../data/raw]
"""

import argparse
import json
import xml.etree.ElementTree as ET
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import httpx

from . import feeds
from .extract import extract_models, extract_upcs


def _filled(rows: list[dict], key: str) -> bool:
    return any((row.get(key) or "").strip() for row in rows)


def profile_cpsc(body: bytes) -> dict[str, int]:
    """Count how many recalls have each field we would like to match on."""
    recalls = json.loads(body)
    checks: dict[str, Callable[[dict], bool]] = {
        "barcode field": lambda r: _filled(r["ProductUPCs"], "UPC"),
        "barcode in text": lambda r: bool(extract_upcs(r["Description"])),
        "model field": lambda r: _filled(r["Products"], "Model"),
        "model in text": lambda r: bool(extract_models(r["Description"])),
        "product name": lambda r: _filled(r["Products"], "Name"),
        "manufacturer": lambda r: bool(r["Manufacturers"]),
        "date": lambda r: bool(r["RecallDate"]),
        "link": lambda r: bool(r["URL"]),
    }
    counts = {name: sum(map(check, recalls)) for name, check in checks.items()}
    return {"records": len(recalls), **counts}


def profile_fda(body: bytes) -> dict[str, int]:
    items = ET.fromstring(body).findall("./channel/item")
    counts = {
        tag: sum(bool((item.findtext(tag) or "").strip()) for item in items)
        for tag in ("title", "description", "pubDate", "link")
    }
    return {"records": len(items), **counts}


def profile_fsis(body: bytes) -> dict[str, int]:
    return {"records": len(json.loads(body))}


def profile_nhtsa(body: bytes) -> dict[str, int]:
    return {"records": len(json.loads(body)["results"])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--save", type=Path, help="keep the raw downloads here")
    args = parser.parse_args()

    today = date.today()
    since = today - timedelta(days=args.days)
    with feeds.make_client() as client:
        sources = {
            "cpsc": (lambda: feeds.fetch_cpsc(client, since), profile_cpsc),
            "fsis": (lambda: feeds.fetch_fsis(client), profile_fsis),
            "fda": (lambda: feeds.fetch_fda(client), profile_fda),
            # One vehicle is enough to see that the API answers.
            "nhtsa": (
                lambda: feeds.fetch_nhtsa(client, "honda", "civic", 2020),
                profile_nhtsa,
            ),
        }
        for name, (fetch, profile) in sources.items():
            print(f"\n{name}")
            try:
                body = fetch()
            except httpx.HTTPStatusError as error:
                print(f"  refused: HTTP {error.response.status_code}")
                continue
            except httpx.HTTPError as error:
                print(f"  failed: {type(error).__name__}")
                continue
            if args.save:
                folder = args.save / name
                folder.mkdir(parents=True, exist_ok=True)
                (folder / f"{today}.raw").write_bytes(body)
            for field, count in profile(body).items():
                print(f"  {field:<16} {count}")


if __name__ == "__main__":
    main()
