"""What every source is turned into before it is saved."""

import html
import re
from dataclasses import dataclass, field
from datetime import date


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
    # Company names, when the source gives them separately.
    makers: list[str] = field(default_factory=list)


def clean_text(value: str | None) -> str:
    """Remove HTML and collapse runs of whitespace."""
    text = html.unescape(value or "")
    text = re.sub(r"</?[a-zA-Z][^>]*>", " ", text)
    return " ".join(text.split())
