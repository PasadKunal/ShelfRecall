"""Turn raw USDA records into clean recalls.

USDA's Food Safety and Inspection Service (FSIS) covers meat, poultry and egg
products. Each notice is listed once per language, so only English is kept.
"""

import re
from datetime import date

from .extract import extract_upcs
from .recall import Product, Recall, clean_text

_LIST_ITEM = re.compile(r"<li\b[^>]*>(.*?)</li>", re.IGNORECASE | re.DOTALL)
_LIST = re.compile(r"<ul\b[^>]*>(.*?)</ul>", re.IGNORECASE | re.DOTALL)
# What is printed on the label. Notices use curly and straight quotes.
_QUOTED = re.compile(r"[“\"]([^“”\"]{3,}?)[,.]?[”\"]")
# From here on an item lists dates and codes, not the product.
_CODES = re.compile(
    r",?\s*\b(?:(?:with|and|bearing|having|that have|which have)\s+)*(?:an?\s+|the\s+)?"
    r"(?:lot|case code|package code|pack(?:ag(?:e|ing))? date|(?:best|use|sell|freeze|enjoy)"
    r"[ -](?:if|by|before|or)|expir\w*|exp\b|production (?:code|date)|produced on|julian|upc"
    r"|item (?:number|code|no)|product code|sku|establishment number|est\b|time ?stamp|cert)",
    re.IGNORECASE,
)


def is_english(raw: dict) -> bool:
    return raw["langcode"] == "English"


def product_name(item: str) -> str:
    """Keep the product and drop its dates and codes."""
    start = _CODES.split(item, maxsplit=1)[0]
    quoted = [text.strip() for text in _QUOTED.findall(start) if re.search("[A-Za-z]{3}", text)]
    return " / ".join(dict.fromkeys(quoted)) or start.strip(" •·-,.;:")


def _items(raw: dict) -> list[str]:
    items = [clean_text(item) for item in raw["field_product_items"]]
    if not items:
        # Older notices only list the products in the text. The first list is
        # the products, and any later one is advice such as cooking steps.
        first_list = _LIST.search(raw["field_summary"])
        if first_list:
            items = [clean_text(item) for item in _LIST_ITEM.findall(first_list.group(1))]
    return [item for item in items if item]


def parse_recall(raw: dict) -> Recall:
    title = clean_text(raw["field_title"])
    summary = clean_text(raw["field_summary"])
    items = _items(raw)
    names = dict.fromkeys(name for name in map(product_name, items) if name)
    # Items come first, because only the start of a description is indexed.
    description = " ".join(items) + " " + summary if raw["field_product_items"] else summary
    return Recall(
        source="fsis",
        recall_number=raw["field_recall_number"].strip(),
        title=title,
        description=description.strip(),
        hazard=", ".join(raw["field_recall_reason"]),
        remedy="",
        recall_date=date.fromisoformat(raw["field_recall_date"]),
        url=re.sub(r"^http:", "https:", raw["field_recall_url"].strip()),
        # Food has lot codes and dates, not model numbers.
        models=[],
        upcs=extract_upcs(description),
        products=[Product(name, "") for name in names] or [Product(title, "")],
        makers=[clean_text(name) for name in raw["field_establishment"]],
    )
