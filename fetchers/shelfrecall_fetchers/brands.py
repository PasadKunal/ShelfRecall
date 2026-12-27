"""Work out which words in the notices are brand names.

CPSC has no brand field. But notices write ordinary words in lowercase ("the
crib") and names with a capital ("Graco"), so counting both tells them apart.
"""

import re
from collections import Counter
from collections.abc import Iterable

import psycopg

_HAZARD = r" Due to | Because |;|\("
_WORD = re.compile(r"[A-Za-z][A-Za-z'’]*[A-Za-z]")

# Capitalized in notices, but they don't identify a maker.
_NOT_BRANDS = set(
    """cpsc announce announces recall recalls recalled inc llc ltd co corp corporation
    company companies group international industries enterprises usa us america american
    north china elite pro plus series amazon trading imports technologies technology
    design designs brands store stores products world super ii iii john
    led atv atvs utv utvs rov rovs tv dvd cd usb ac dc lp
    christmas halloween easter""".split()
)

_COMPANY_ENDINGS = re.compile(
    r"(?:\s+(?:inc|llc|ltd|co|corp|corporation|company|group|international|industries|products|usa))+$"
)
_MAKER = (
    re.compile(r"\bRecalled by (.+)", re.IGNORECASE),
    re.compile(r"\bPrompts? (.+?) to Recall\b", re.IGNORECASE),
    re.compile(r"^(?:CPSC(?:,| and) )?(.+?)(?: Voluntarily| Expands?)? Recalls\b"),
    re.compile(r"^CPSC(?:,| and) (.+?) Announce"),
)


def normalize(text: str) -> str:
    """Lowercase, without punctuation. The matcher treats typed text the same way."""
    text = re.sub(r"['’®™]", "", text.lower())
    return " ".join(re.findall(r"[^\W_]+", text))


def find_common_words(texts: Iterable[str]) -> set[str]:
    lower: Counter[str] = Counter()
    capital: Counter[str] = Counter()
    for text in texts:
        for word in set(_WORD.findall(text)):
            (lower if word.islower() else capital)[normalize(word)] += 1
    return {
        word
        for word, count in lower.items()
        if count >= 2 and count >= 0.1 * capital[word]
    }


def find_brands(title: str, names: list[str], common: set[str]) -> set[str]:
    # What follows is the hazard or the shop, not the maker.
    title = re.split(rf"{_HAZARD}| Sold ", title, flags=re.IGNORECASE)[0]

    brands = {
        word
        for word in map(normalize, _WORD.findall(" ".join([title, *names])))
        if len(word) > 1 and word not in common and word not in _NOT_BRANDS
    }
    # Full company names catch brands made of ordinary words, like "Old Navy".
    for pattern in _MAKER:
        if match := pattern.search(title):
            maker = _COMPANY_ENDINGS.sub("", normalize(match.group(1)))
            if maker and len(maker.split()) <= 4 and maker not in _NOT_BRANDS:
                brands.add(maker)
            break
    return brands


def rebuild_words(connection: psycopg.Connection) -> None:
    """Index the words of every stored notice. The caller commits."""
    connection.execute("DELETE FROM recall_words")
    connection.execute("DELETE FROM word_counts")
    connection.execute(
        """
        INSERT INTO recall_words (recall_id, words)
        SELECT r.id,
               setweight(to_tsvector('english',
                   regexp_replace(r.title, %s, '', 'i') || ' ' ||
                   string_agg(p.name || ' ' || p.product_type, ' ')), 'A') ||
               setweight(to_tsvector('english', left(r.description, 600)), 'D')
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        GROUP BY r.id
        """,
        (f"({_HAZARD}).*",),
    )
    connection.execute(
        """
        INSERT INTO word_counts (word, notices)
        SELECT word, ndoc FROM ts_stat('SELECT words FROM recall_words')
        """
    )


def rebuild_brands(connection: psycopg.Connection) -> int:
    """Recalculate brands for every stored recall. The caller commits."""
    rows = connection.execute(
        """
        SELECT r.id, r.title, concat_ws(' ', r.description, r.hazard, r.remedy),
               array_agg(p.name)
        FROM recalls r JOIN recalled_products p ON p.recall_id = r.id
        GROUP BY r.id
        """
    ).fetchall()
    common = find_common_words(text for _, _, text, _ in rows)
    count = 0
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM common_words")
        cursor.execute("DELETE FROM recall_brands")
        with cursor.copy("COPY common_words (word) FROM STDIN") as copy:
            for word in common:
                copy.write_row((word,))
        with cursor.copy("COPY recall_brands (recall_id, brand) FROM STDIN") as copy:
            for recall_id, title, _, names in rows:
                for brand in find_brands(title, names, common):
                    copy.write_row((recall_id, brand))
                    count += 1
    return count
