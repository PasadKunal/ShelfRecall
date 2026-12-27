"""Turn raw CPSC records into clean recalls."""

import html
import re
from dataclasses import dataclass
from datetime import date

from .extract import extract_models, extract_upcs


@dataclass(frozen=True)
class Product:
    name: str
    product_type: str


@dataclass(frozen=True)
class Recall:
    source: str
    recall_number: str
    title: str
    description: str
    hazard: str
    remedy: str
    recall_date: date
    url: str
    models: list[str]
    upcs: list[str]
    products: list[Product]


def clean_text(value: str | None) -> str:
    """Remove HTML and collapse runs of whitespace."""
    text = html.unescape(value or "")
    text = re.sub(r"</?[a-zA-Z][^>]*>", " ", text)
    return " ".join(text.split())


def clean_url(value: str) -> str:
    """Repair the typos seen in the feed: "https:/www" and "hhttps://"."""
    return re.sub(r"^h+(ttps?):/+", r"h\1://", value.strip())


def _products(raw: dict, title: str) -> list[Product]:
    by_name: dict[str, Product] = {}
    for item in raw["Products"]:
        name = clean_text(item["Name"])
        if name:
            by_name.setdefault(name, Product(name, clean_text(item["Type"])))
    # Some old notices name no product. The title is the next best description.
    return list(by_name.values()) or [Product(title, "")]


def _upcs(raw: dict, description: str) -> list[str]:
    digits = [re.sub(r"\D", "", item["UPC"] or "") for item in raw["ProductUPCs"]]
    codes = [code for code in digits if 8 <= len(code) <= 14]
    return list(dict.fromkeys(codes + extract_upcs(description)))


def parse_recall(raw: dict) -> Recall:
    title = clean_text(raw["Title"])
    description = clean_text(raw["Description"])
    return Recall(
        source="cpsc",
        recall_number=raw["RecallNumber"].strip(),
        title=title,
        description=description,
        hazard=" ".join(clean_text(item["Name"]) for item in raw["Hazards"]),
        remedy=" ".join(clean_text(item["Name"]) for item in raw["Remedies"]),
        recall_date=date.fromisoformat(raw["RecallDate"][:10]),
        url=clean_url(raw["URL"]),
        models=extract_models(description),
        upcs=_upcs(raw, description),
        products=_products(raw, title),
    )
