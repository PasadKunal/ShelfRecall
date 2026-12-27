"""Decide whether a typed item looks like a recalled product.

The rules, in order:
  same barcode                          -> likely match
  same model, and same brand or product -> likely match
  same brand and same kind of product   -> check this
  anything else                         -> no match found
"""

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from functools import lru_cache

import psycopg

from .text import barcodes, is_typo, model_codes, stem, words

MAX_MATCHES = 5

# At least this share of the product words must appear in the notice.
PRODUCT_WORDS_NEEDED = 0.5

# They describe an item but don't say what it is.
_DESCRIBING = {
    stem(word)
    for word in """a an and the of for with in on or by to from old new used vintage
    black white blue red green pink gray grey brown yellow purple orange beige navy
    small medium large mini big size set pack box piece baby infant toddler kid child
    children boy girl men women youth adult model number item brand no style sku upc
    wooden wood metal plastic electric portable color""".split()
}


class Answer(StrEnum):
    LIKELY = "Likely match"
    CHECK = "Check this"
    NONE = "No match found"


@dataclass(frozen=True)
class Match:
    answer: Answer
    recall_number: str
    title: str
    url: str
    recall_date: date
    reasons: list[str]
    score: float


@dataclass(frozen=True)
class Result:
    item: str
    answer: Answer
    matches: list[Match] = field(default_factory=list)
    note: str = ""


@dataclass(frozen=True)
class _Line:
    """What we understood from the typed text."""

    tokens: list[str]
    common: set[str]
    barcodes: list[str]
    models: set[str]
    # Brand in the index -> the words the person typed for it.
    brands: dict[str, tuple[str, ...]]


def _read_line(connection: psycopg.Connection, item: str) -> _Line:
    tokens = words(item)
    known = connection.execute(
        "SELECT word FROM common_words WHERE word = ANY(%s)", (tokens,)
    )
    common = {word for (word,) in known}

    phrases = {
        " ".join(tokens[start:end]): tuple(tokens[start:end])
        for start in range(len(tokens))
        for end in range(start + 1, min(start + 4, len(tokens)) + 1)
    }
    rows = connection.execute(
        "SELECT DISTINCT brand FROM recall_brands WHERE brand = ANY(%s)", (list(phrases),)
    )
    brands = {brand: phrases[brand] for (brand,) in rows}

    # Only look for typos in words that mean nothing to us as typed.
    understood = common | {word for typed in brands.values() for word in typed}
    connection.execute("SELECT set_config('pg_trgm.similarity_threshold', '0.2', true)")
    for word in set(tokens) - understood:
        if len(word) < 5 or not word.isalpha():
            continue
        rows = connection.execute(
            "SELECT DISTINCT brand FROM recall_brands WHERE brand %% %s", (word,)
        )
        brands |= {brand: (word,) for (brand,) in rows if is_typo(word, brand)}

    return _Line(tokens, common, barcodes(item), model_codes(item), brands)


def _candidates(connection: psycopg.Connection, line: _Line) -> list[tuple]:
    """Fetch every recall that shares a barcode, model or brand with the line."""
    return connection.execute(
        """
        SELECT r.recall_number, r.title, r.url, r.recall_date, r.description,
               r.model_keys, r.upc_keys,
               (SELECT string_agg(p.name || ' ' || p.product_type, ' ')
                FROM recalled_products p WHERE p.recall_id = r.id),
               ARRAY(SELECT b.brand FROM recall_brands b
                     WHERE b.recall_id = r.id AND b.brand = ANY(%(brands)s))
        FROM recalls r
        WHERE r.upc_keys && %(upcs)s
           OR r.model_keys && %(models)s
           OR r.id IN (SELECT recall_id FROM recall_brands WHERE brand = ANY(%(brands)s))
        """,
        {
            "upcs": line.barcodes,
            "models": list(line.models),
            "brands": list(line.brands),
        },
    ).fetchall()


# Lines in one list often hit the same big brands, so notices are read once and
# remembered. The text itself is the key, so an updated notice is read again.
@lru_cache(maxsize=4096)
def _notice_words(notice: str) -> frozenset[str]:
    return frozenset(stem(word) for word in words(notice))


@lru_cache(maxsize=1024)
def _notice_codes(notice: str) -> frozenset[str]:
    return frozenset(model_codes(notice))


def _product_overlap(line: _Line, brand_words: set[str], notice: str) -> float:
    """Share of the typed product words that the notice also uses."""
    notice_words = _notice_words(notice)
    hits = total = 0
    for word in set(line.tokens) - brand_words:
        root = stem(word)
        if root in _DESCRIBING or not word.isalpha():
            continue
        found = root in notice_words or (
            word not in line.common and any(is_typo(root, w) for w in notice_words)
        )
        # An unknown word that isn't in the notice may be a series name. It
        # shouldn't count against the match.
        if found or word in line.common:
            total += 1
            hits += found
    return hits / total if total else 0.0


def _is_distinctive(code: str) -> bool:
    """"255" could be anything. "ZL2672112" could not."""
    return len(code) >= 6 or (len(code) >= 4 and not code.isdigit())


def _score(line: _Line, row: tuple) -> Match | None:
    number, title, url, recall_date, description, models, upcs, products, brands = row

    def match(answer: Answer, score: float, reasons: list[str]) -> Match:
        return Match(answer, number, title, url, recall_date, reasons, score)

    if set(line.barcodes) & set(upcs):
        return match(Answer.LIKELY, 100, ["The barcode is listed in the notice"])

    brand_words = {word for brand in brands for word in line.brands[brand]}
    overlap = _product_overlap(line, brand_words, f"{title} {products}")
    same_product = overlap >= PRODUCT_WORDS_NEEDED

    same_model = line.models & set(models)
    if brands and line.models and not same_model:
        # The extractor misses some codes, so look in the text as well.
        in_text = _notice_codes(f"{title} {products} {description}")
        same_model = {
            code
            for code in line.models & in_text
            if _is_distinctive(code) and not code.isdigit()
        }

    reasons = []
    if brands:
        reasons.append(f"Same brand: {max(brands, key=len)}")
    if same_product:
        reasons.append("Same kind of product")
    score = 40 * bool(brands) + 30 * overlap

    if same_model and (
        brands or (same_product and any(map(_is_distinctive, same_model)))
    ):
        reasons.append(f"Same model: {max(same_model, key=len)}")
        return match(Answer.LIKELY, score + 30, reasons)
    if brands and same_product:
        reasons.append("Compare the model number and dates on the label with the notice")
        return match(Answer.CHECK, score, reasons)
    return None


def _missing_detail(line: _Line) -> str:
    """Say what to add when the line is too vague to check properly."""
    names = [word for word in line.tokens if word.isalpha() and word not in line.common]
    if not names and not line.brands and not line.barcodes:
        return "Add the brand if you can find it. We can't check this item without one."
    typed_as_brand = {word for typed in line.brands.values() for word in typed}
    if not any(
        word in line.common
        and word not in typed_as_brand
        and stem(word) not in _DESCRIBING
        for word in line.tokens
    ):
        return "Add what kind of product it is, such as crib or heater."
    return ""


def check_item(connection: psycopg.Connection, item: str) -> Result:
    line = _read_line(connection, item)
    scored = [_score(line, row) for row in _candidates(connection, line)]
    matches = sorted(
        (match for match in scored if match),
        key=lambda m: (m.answer is Answer.LIKELY, m.score, m.recall_date),
        reverse=True,
    )
    if not matches:
        return Result(item, Answer.NONE, note=_missing_detail(line))
    return Result(item, matches[0].answer, matches[:MAX_MATCHES])
