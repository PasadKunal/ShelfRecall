"""Turn NHTSA's bulk recall files into clean car seat recalls.

The files cover vehicles, tires and equipment too, and only child seats are kept.
They are described in https://static.nhtsa.gov/odi/ffdd/rcl/RCL.txt.
"""

import io
import re
import zipfile
from collections.abc import Iterable, Iterator
from datetime import datetime

from .extract import extract_models
from .recall import Product, Recall, clean_text

NOTICE_URL = "https://www.nhtsa.gov/?nhtsaId="

# Position of each field we use, counted from 0.
_CAMPAIGN, _MAKE, _MODEL = 1, 2, 3
_MAKER, _TYPE, _RECEIVED = 7, 10, 15
_DEFECT, _CONSEQUENCE, _REMEDY = 19, 20, 21
_CHILD_SEAT = "C"
MAX_MODELS_IN_TITLE = 3

Row = list[str]


def read_seats(zipped: bytes) -> Iterator[Row]:
    """Read line by line, because the unzipped file is over 300 MB."""
    with zipfile.ZipFile(io.BytesIO(zipped)) as archive:
        with archive.open(archive.namelist()[0]) as file:
            for line in io.TextIOWrapper(file, encoding="utf-8", errors="replace", newline="\n"):
                row = line.rstrip("\r\n").split("\t")
                if len(row) > _REMEDY and row[_TYPE] == _CHILD_SEAT:
                    yield row


def _nice(name: str) -> str:
    """"SAFETY 1ST" -> "Safety 1st", but codes such as "LX" and "E9L54E7" stay."""
    words = clean_text(name).split()
    return " ".join(
        re.sub(r"[A-Z]+", lambda part: part.group().capitalize(), word)
        if re.fullmatch(r"[^\d]*[AEIOUY][^\d]*|[^\d]{4,}", word)
        else word.lower() if re.fullmatch(r"\d+(?:ST|ND|RD|TH)|\d-IN-\d", word)
        else word
        for word in words
    )


def _codes(models: list[str]) -> list[str]:
    """Codes inside model names, which are what is printed on the seat."""
    found = re.findall(r"[A-Z0-9]+(?:-[A-Z0-9]+)*", " ".join(models))
    return [
        code
        for code in found
        if len(code) >= 4
        and re.search(r"\d", code)
        and not re.fullmatch(r"(?:19|20)\d\d|\d-IN-\d", code)
    ]


def parse_campaign(rows: list[Row]) -> Recall:
    """One recall has a row for every model and part."""
    first = rows[0]
    makes = list(dict.fromkeys(_nice(row[_MAKE]) for row in rows))
    models = list(dict.fromkeys(_nice(row[_MODEL]) for row in rows))
    shown = ", ".join(models[:MAX_MODELS_IN_TITLE])
    more = len(models) - MAX_MODELS_IN_TITLE
    if more > 0:
        shown += f" and {more} more"
    defect = clean_text(first[_DEFECT])
    return Recall(
        source="nhtsa",
        recall_number=first[_CAMPAIGN],
        title=f"{' and '.join(makes)} car seats: {shown}",
        description=defect,
        hazard=clean_text(first[_CONSEQUENCE]),
        remedy=clean_text(first[_REMEDY]),
        recall_date=datetime.strptime(first[_RECEIVED], "%Y%m%d").date(),
        url=NOTICE_URL + first[_CAMPAIGN],
        models=list(dict.fromkeys(extract_models(defect) + _codes(models))),
        upcs=[],
        products=[Product(model, "Child car seat") for model in models],
        makers=list(dict.fromkeys([*makes, clean_text(first[_MAKER])])),
    )


def parse_recalls(rows: Iterable[Row]) -> list[Recall]:
    campaigns: dict[str, list[Row]] = {}
    for row in rows:
        campaigns.setdefault(row[_CAMPAIGN], []).append(row)
    return [parse_campaign(rows) for rows in campaigns.values()]
