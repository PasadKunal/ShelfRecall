"""Decide whether a typed item looks like a recalled product.

The rules, in order:
  same barcode                          -> likely match
  same model, and same brand or product -> likely match
  same brand and a similar description  -> check this, if it's the same kind of item
  three product words and a close fit   -> check this, if it fits few notices
  too vague to say                      -> need more detail
  anything else                         -> no match found

The limits below were chosen on the tuning half of the test set in eval/.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from functools import lru_cache

import psycopg

from .text import barcodes, code_parts, is_typo, model_codes, other_names, stem, words

MAX_MATCHES = 5

# How much of the typed line a notice has to cover, from 0 to 1.
FIT_WITH_BRAND = 0.6
FIT_WITHOUT_BRAND = 0.75
# A closer fit than this is shown even if the notice never names the main word.
CLOSE_FIT = 0.8
# "Oil painting" shares two words with a lighter fluid recall. Three is evidence.
WORDS_WITHOUT_BRAND = 3
WORDS_FOR_DESCRIBED_BRAND = 2
# If more notices than this fit a line without a brand, it is too vague.
MAX_WITHOUT_BRAND = 40
# A word is used as a brand if it is the maker in this share of its notices.
BRAND_SHARE = 0.1

# Ordinary words this long are corrected when one letter is off.
MIN_FIXED_WORD = 6

ADD_BRAND = (
    "We can't tell the brand from this. Add the brand and, if you can find it, the "
    "model number."
)

_ACCESSORIES = {
    stem(word)
    for word in """case cover bag belt filter remote mount bracket parts clothes
    manual refill holder strap sleeve""".split()
}

# They describe an item but don't say what it is.
_DESCRIBING = {
    stem(word)
    for word in """a an and the of for with in on or by to from old new used vintage
    black white blue red green pink gray grey brown yellow purple orange beige navy
    small medium large mini big size set pack box piece baby infant toddler kid child
    children boy girl men women youth adult model number item brand no style sku upc
    wooden wood metal plastic electric portable color""".split()
}

# Every car seat notice is about a car seat, so these don't point to one of them.
_CAR_SEAT_WORDS = {
    stem(word) for word in "car seat booster convertible base cover carrier travel".split()
}


# What follows these isn't the item itself: "stroller with cup holder".
_JOINING = {"with", "for", "in", "on", "from", "by", "w"}


class Answer(StrEnum):
    LIKELY = "Likely match"
    CHECK = "Check this"
    # We looked, but the line fits too many products for "no match" to mean much.
    DETAIL = "Need more detail"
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
    recall_id: int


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
    # Words that came from something like "ZX-1005".
    code_parts: list[str]
    # Brand in the index -> the words the person typed for it.
    brands: dict[str, tuple[str, ...]]
    # Typed word -> what a notice might say instead, such as "remote control" for "rc".
    other_names: dict[str, set[str]]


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

    # Only look for typos in words that mean nothing to us as typed. If notices
    # use a word, such as "shakes", it isn't a misspelling of a brand.
    in_notices = connection.execute(
        """
        SELECT typed FROM unnest(%s::text[]) AS typed
        WHERE EXISTS (SELECT FROM word_counts
                      WHERE word = ANY(tsvector_to_array(to_tsvector('english', typed)))
                        AND notices >= 2)
        """,
        (tokens,),
    )
    understood = (
        common
        | {word for typed in brands.values() for word in typed}
        | {word for (word,) in in_notices}
    )
    connection.execute("SELECT set_config('pg_trgm.similarity_threshold', '0.2', true)")
    for word in dict.fromkeys(tokens):
        if word in understood:
            continue
        if len(word) < 5 or not word.isalpha():
            continue
        rows = connection.execute(
            # Closest first, so the same line always gets the same answer.
            """
            SELECT real, is_brand FROM (
                SELECT DISTINCT brand AS real, true AS is_brand
                FROM recall_brands WHERE brand %% %s
                UNION ALL SELECT word, false FROM common_words WHERE word %% %s
            ) AS known ORDER BY similarity(real, %s) DESC, is_brand DESC, real
            """,
            (word, word, word),
        )
        close = [(real, is_brand) for real, is_brand in rows if is_typo(word, real)]
        # "Batery" is closer to battery than to a brand called Bakery. Short words are
        # left alone: "linge", from the brand La Linge, is one letter from hinge.
        if close and not close[0][1] and len(word) >= MIN_FIXED_WORD:
            fixed = close[0][0]
            tokens = [fixed if token == word else token for token in tokens]
            common.add(fixed)
        else:
            brands |= {real: (word,) for real, is_brand in close if is_brand}

    # "Safety 1st" and "4moms" look like model numbers but are names.
    names = {"".join(typed).upper() for typed in brands.values()}
    models = model_codes(item) - names
    others = other_names(tokens)
    parts = {word for names in others.values() for name in names for word in name.split()}
    rows = connection.execute(
        "SELECT word FROM common_words WHERE word = ANY(%s)", (list(parts),)
    )
    real = {word for (word,) in rows}
    others = {
        token: kept
        for token, names in others.items()
        if (kept := {name for name in names if real.issuperset(name.split())})
    }
    return _Line(tokens, common, barcodes(item), models, code_parts(item), brands, others)


def _fits(connection: psycopg.Connection, line: _Line) -> dict[int, float]:
    """How well each notice covers the typed words, from 0 to 1.

    Rare words weigh more than common ones. Words found only in a notice's
    description count for half. Parts of a model number can only help: when the
    notice doesn't list the number, that proves nothing.
    """
    text = " ".join(line.tokens)
    for brand, typed in line.brands.items():
        # Search for the real spelling of a misspelled brand. Only the closest one
        # is used, because after that the typed word is gone from the text.
        if len(typed) == 1 and " " not in brand:
            text = re.sub(rf"\b{re.escape(typed[0])}\b", brand, text)
    rows = connection.execute(
        """
        WITH other AS (
            -- Every typed word, and what a notice might call it instead.
            SELECT word, phraseto_tsquery('english', name) AS name
            FROM unnest(%(others)s::text[], %(names)s::text[]) AS o (typed, name),
                 unnest(tsvector_to_array(to_tsvector('english', typed))) AS word
        ), typed AS (
            SELECT word, word = ANY(tsvector_to_array(to_tsvector('english', %(codes)s)))
                         AS optional,
                   ln((SELECT count(*) + 1.0 FROM recall_words)
                            / (coalesce(notices, 0) + 1)) AS weight,
                   (SELECT string_agg(name::text, ' | ') FROM (
                        SELECT quote_literal(t.word) AS name
                        UNION SELECT '(' || o.name::text || ')' FROM other o
                        WHERE o.word = t.word AND numnode(o.name) > 0) AS names) AS names
            FROM unnest(tsvector_to_array(to_tsvector('english', %(text)s))) AS t (word)
            LEFT JOIN word_counts USING (word)
            WHERE word !~ '^[0-9]{1,2}$'
        )
        SELECT n.recall_id,
               sum(weight * CASE WHEN n.words @@ in_name THEN 1 ELSE 0.5 END)
               / ((SELECT coalesce(sum(weight), 0) FROM typed WHERE NOT optional)
                  + coalesce(sum(weight) FILTER (WHERE optional), 0))
        FROM (SELECT *, regexp_replace(names, '''(?=[ )]|$)', ''':A', 'g')::tsquery AS in_name
              FROM typed) AS typed
        JOIN recall_words n ON n.words @@ names::tsquery
        GROUP BY n.recall_id
        HAVING count(*) >= 2
        """,
        {
            "text": text,
            "codes": " ".join(line.code_parts),
            "others": [word for word, names in line.other_names.items() for _ in names],
            "names": [name for names in line.other_names.values() for name in names],
        },
    )
    return {recall_id: float(fit) for recall_id, fit in rows}


def _candidates(
    connection: psycopg.Connection, line: _Line, recall_ids: list[int]
) -> list[tuple]:
    """Fetch the given recalls, and any that share a barcode or model."""
    return connection.execute(
        """
        SELECT r.id, r.source, r.recall_number, r.title, r.url, r.recall_date, r.description,
               r.model_keys, r.upc_keys,
               (SELECT string_agg(p.name || ' ' || p.product_type, ' ')
                FROM recalled_products p WHERE p.recall_id = r.id),
               ARRAY(SELECT b.brand FROM recall_brands b
                     WHERE b.recall_id = r.id AND b.brand = ANY(%(brands)s))
        FROM recalls r
        WHERE r.id = ANY(%(ids)s) OR r.upc_keys && %(upcs)s
           OR r.model_keys && %(models)s
           -- The model may only be in the text of one of the brand's notices.
           OR (%(models)s::text[] <> '{}' AND r.id IN (
               SELECT recall_id FROM recall_brands WHERE brand = ANY(%(brands)s)))
        """,
        {
            "ids": recall_ids,
            "upcs": line.barcodes,
            "models": list(line.models),
            "brands": list(line.brands),
        },
    ).fetchall()


# Lines in one list often hit the same notices, so each is read once and
# remembered. The text itself is the key, so an updated notice is read again.
@lru_cache(maxsize=4096)
def _notice_words(notice: str) -> frozenset[str]:
    """Its words, and its neighbouring words as one, so "mini fridge" is a "minifridge"."""
    found = [stem(word) for word in words(notice)]
    joined = {
        "".join(found[start : start + size])
        for size in (2, 3)
        for start in range(len(found) - size + 1)
    }
    return frozenset(joined.union(found))


@lru_cache(maxsize=1024)
def _notice_codes(notice: str) -> frozenset[str]:
    return frozenset(model_codes(notice))


_CAPITAL_RUN = re.compile(r"[A-Z][\w'’]*(?: [A-Z][\w'’]*)*")


@lru_cache(maxsize=4096)
def _named_in(description: str) -> frozenset[str]:
    """Capitalized words in the running text of a notice, and pairs of them that it
    calls a brand. Other pairs can be a kind of product, such as "Zero Turn"."""
    names = set()
    for run in _CAPITAL_RUN.finditer(description):
        found = words(run.group())
        names.update(found)
        nearby = description[max(0, run.start() - 25) : run.end() + 25]
        if "brand" in nearby.lower():
            names.update(" ".join(pair) for pair in zip(found, found[1:], strict=False))
    return frozenset(names)


def _described_brands(line: _Line, description: str) -> dict[str, tuple[str, ...]]:
    """Brands a notice mentions only in its text, such as "sold under the Betty Blue
    brand name". A single word has to be a brand we know."""
    named = _named_in(description)
    pairs = {
        f"{a} {b}": (a, b)
        for a, b in zip(line.tokens, line.tokens[1:], strict=False)
        if not {stem(a), stem(b)} & _DESCRIBING and not (a.isdigit() or b.isdigit())
    }
    single = {
        brand: typed
        for brand, typed in line.brands.items()
        if " " not in brand and brand not in line.common
    }
    return {name: typed for name, typed in (pairs | single).items() if name in named}


def _main_word(line: _Line) -> str:
    """The word that says what the item is: "bell" in "schwinn bike bell 2 inch"."""
    typed_as_brand = {word for typed in line.brands.values() for word in typed}
    main = ""
    for before, word in zip(["", *line.tokens], line.tokens, strict=False):
        if main and word in _JOINING:
            break
        if (
            word.isalpha()
            and not before.isdigit()  # "30 amp" is a size.
            and word in line.common
            and word not in typed_as_brand
            and stem(word) not in _DESCRIBING | _CAR_SEAT_WORDS
        ):
            main = word
    return main


def _is_about(notice_words: frozenset[str], main: str) -> bool:
    """Whether the notice has the word, or a close form such as "heating" for "heater"."""
    if stem(main) in notice_words:
        return True
    root = re.sub(r"(er|or|ing|s)$", "", stem(main))
    return len(root) >= 4 and any(
        root + ending in notice_words for ending in ("", "er", "or", "ing", "e")
    )


def _is_distinctive(code: str) -> bool:
    """"255" could be anything. "ZL2672112" could not."""
    return len(code) >= 5 or (len(code) >= 4 and not code.isdigit())


def _score(
    line: _Line, row: tuple, fit: float, described: dict[str, tuple[str, ...]]
) -> Match | None:
    recall_id, source, number, title, url, recall_date, description, *rest = row
    models, upcs, products, brands = rest
    known = described | line.brands
    brands = brands or list(described)

    def match(answer: Answer, score: float, reasons: list[str]) -> Match:
        return Match(answer, number, title, url, recall_date, reasons, score, recall_id)

    if set(line.barcodes) & set(upcs):
        return match(Answer.LIKELY, 100, ["The barcode is listed in the notice"])

    notice_words = _notice_words(f"{title} {products}")
    typed_words = {stem(word) for word in line.tokens}
    same_words = {
        stem(word)
        for word, names in line.other_names.items()
        if any("".join(map(stem, name.split())) in notice_words for name in names)
    }
    brand_words = {stem(word) for brand in brands for word in known[brand]}
    product_words = (typed_words & notice_words | same_words) - brand_words - _DESCRIBING

    same_model = line.models & set(models)
    if brands and line.models and not same_model:
        # The extractor misses some codes, so look in the text as well.
        in_text = _notice_codes(f"{title} {products} {description}")
        same_model = {
            code
            for code in line.models & in_text
            if _is_distinctive(code) and not code.isdigit()
        }

    # "Gen 2" is a brand called Gen and a small number, not a brand and its model.
    same_model = {
        code
        for code in same_model
        if not any(
            re.fullmatch(re.escape(brand.replace(" ", "").upper()) + r"\d{1,2}", code)
            for brand in brands
        )
    }

    reasons = [f"Same brand: {max(brands, key=len)}"] if brands else []
    score = 40 * bool(brands) + 30 * fit
    if same_model and (
        brands or (product_words and any(map(_is_distinctive, same_model)))
    ):
        reasons.append(f"Same model: {max(same_model, key=len)}")
        return match(Answer.LIKELY, score + 30, reasons)

    # A phone case isn't a phone, unless the notice is about cases.
    if (typed_words & _ACCESSORIES) - notice_words:
        return None
    # A rare brand name can cover most of the line by itself, so a product word
    # has to agree too.
    main = _main_word(line)
    if brands:
        # A brand that is only mentioned in the text is weaker evidence.
        needed = WORDS_FOR_DESCRIBED_BRAND if described else 1
        similar = len(product_words) >= needed and fit >= FIT_WITH_BRAND
        if similar and fit < CLOSE_FIT and main and stem(main) not in same_words:
            similar = _is_about(notice_words | _notice_words(description), main)
    else:
        if source == "cpsc" and len(product_words) >= 2 and main:
            # One word may come from the text, if the notice is about the main word.
            # Food notices are too alike for this.
            if stem(main) in same_words or _is_about(notice_words, main):
                product_words |= (typed_words & _notice_words(description)) - _DESCRIBING
        similar = len(product_words) >= WORDS_WITHOUT_BRAND and fit >= FIT_WITHOUT_BRAND
        if source == "nhtsa" and not product_words - _CAR_SEAT_WORDS:
            similar = False
    if similar:
        reasons.append("Similar description")
        # Food has lot codes instead of model numbers.
        code = "lot code" if source in ("fsis", "fda") else "model number"
        reasons.append(f"Compare the {code} and dates on the label with the notice")
        return match(Answer.CHECK, score, reasons)
    return None


def _names_a_brand(connection: psycopg.Connection, line: _Line) -> bool:
    """Whether a known brand was typed, and not just a word that is also a brand.

    Chicco is the maker in many of the notices that mention it. Bike and Olive are
    brands too, but in "bike bell" and "olive oil" they are ordinary words.
    """
    if any(" " in brand for brand in line.brands):
        return True
    return connection.execute(
        """
        SELECT EXISTS (
            SELECT FROM unnest(%s::text[]) AS typed (brand)
            WHERE (SELECT count(*) FROM recall_brands b WHERE b.brand = typed.brand)
                  >= %s * (SELECT coalesce(max(notices), 0) FROM word_counts
                           WHERE word = ANY(tsvector_to_array(
                               to_tsvector('english', typed.brand)))))
        """,
        (list(line.brands), BRAND_SHARE),
    ).fetchone()[0]


def _missing_detail(connection: psycopg.Connection, line: _Line) -> str:
    """Say what to add when the line is too vague to check properly."""
    names = [word for word in line.tokens if word.isalpha() and word not in line.common]
    if not names and not line.barcodes and not _names_a_brand(connection, line):
        return ADD_BRAND
    typed_as_brand = {word for typed in line.brands.values() for word in typed}
    if not any(
        word in line.common
        and word not in typed_as_brand
        and stem(word) not in _DESCRIBING
        for word in line.tokens
    ):
        if not line.brands:
            return "Add the brand, and say what kind of product it is."
        return "Add what kind of product it is, such as crib or soup."
    return ""


def check_item(
    connection: psycopg.Connection, item: str, limit: int | None = MAX_MATCHES
) -> Result:
    """Best matches first. A limit of None returns all of them."""
    line = _read_line(connection, item)
    fits = _fits(connection, line)
    close = [id_ for id_, fit in fits.items() if fit >= FIT_WITH_BRAND]
    matches, unbranded = [], []
    for row in _candidates(connection, line, close):
        # Other agencies name the brand. USDA copies labels in capitals.
        described = _described_brands(line, row[6]) if row[1] == "cpsc" and not row[-1] else {}
        match = _score(line, row, fits.get(row[0], 0.0), described)
        if match:
            matches.append(match)
            if match.answer is Answer.CHECK and not row[-1] and not described:
                unbranded.append(match)
    # Without a brand, "wooden crib" fits dozens of notices and points to none.
    too_vague = len(unbranded) > MAX_WITHOUT_BRAND
    if too_vague:
        matches = [match for match in matches if match not in unbranded]
    matches.sort(
        key=lambda m: (m.answer is Answer.LIKELY, m.score, m.recall_date), reverse=True
    )
    if not matches:
        note = ADD_BRAND if too_vague else _missing_detail(connection, line)
        return Result(item, Answer.DETAIL if note else Answer.NONE, note=note)
    return Result(item, matches[0].answer, matches[:limit])
