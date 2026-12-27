"""Turn rows of FDA's public recall table into clean recalls.

This is the list of notices FDA publishes for consumers: food, medicine,
supplements, cosmetics, medical devices and pet food. It isn't openFDA, whose
terms say not to use it for public alerts.
"""

import json
import re
from datetime import datetime

from .recall import Product, Recall, clean_text

SITE = "https://www.fda.gov"
_LINK = re.compile(r'<a href="([^"]+)"')
_NO_BRAND = re.compile(
    r"^(?:multiple|various|several|no|none|n/?a|unbranded|not branded)\b", re.IGNORECASE
)
_BRAND_BREAK = re.compile(r"\s*(?:[,;/|]|\band\b|\bby\b)\s*", re.IGNORECASE)


def read_page(body: bytes) -> tuple[list[list[str]], int]:
    """Return the rows on this page, and how many there are in total."""
    page = json.loads(body)
    return page["data"], page["recordsTotal"]


def split_brands(text: str) -> list[str]:
    """"Don Pancho, HEB and more" -> ["Don Pancho", "HEB"]"""
    if _NO_BRAND.match(text):
        return []
    text = re.sub(r"\bbrands?\s*", "", text, flags=re.IGNORECASE)
    parts = [part.strip(" .") for part in _BRAND_BREAK.split(text)]
    return [part for part in parts if part and part.lower() not in ("more", "others", "other")]


def parse_row(row: list[str]) -> Recall | None:
    """Return None for a row without a link, since a match has to show one."""
    date_cell, brand_cell, product, kind, reason, company = row[:6]
    link = _LINK.search(brand_cell)
    if not link:
        return None
    brand, product, kind, reason, company = map(
        clean_text, (brand_cell, product, kind, reason, company)
    )
    brands = split_brands(brand)
    # The table has no title, so say what it is about in the notice's own words.
    named = product if not brands or brand.lower() in product.lower() else f"{brand} {product}"
    path = link.group(1)
    return Recall(
        source="fda",
        # These notices have no number. The address is what stays the same.
        recall_number=path.rstrip("/").rsplit("/", 1)[-1],
        title=f"{named} ({reason})" if reason else named,
        description=f"{product}. {reason}. {kind}",
        hazard=reason,
        remedy="",
        recall_date=datetime.strptime(clean_text(date_cell), "%m/%d/%Y").date(),
        url=path if path.startswith("http") else SITE + path,
        models=[],
        upcs=[],
        products=[Product(product or named, kind)],
        makers=list(dict.fromkeys([*brands, company])) if company else brands,
    )
