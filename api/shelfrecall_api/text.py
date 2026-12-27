"""Read a typed line: split it into words, model codes and barcodes."""

import re

_UNITS = re.compile(
    r"\d+(?:v|w|kw|mah|in|inch|ft|cm|mm|oz|lb|lbs|kg|g|ml|l|gal|qt|pk|pack|pc|pcs|ct|"
    r"piece|pieces|t|m|mo|months?|yrs?|years?|st|nd|rd|th|x\d+|in\d+)"
)

_SAME_THING = {
    "couch": "sofa",
    "bicycle": "bike",
    "refrigerator": "fridge",
    "television": "tv",
    "pjs": "pajama",
    "pyjama": "pajama",
    "sleepwear": "pajama",
    "pushchair": "stroller",
    "buggy": "stroller",
    "barbecue": "grill",
    "bbq": "grill",
    "loave": "loaf",
}


def words(text: str) -> list[str]:
    """Must split names the way the fetchers' brand index does."""
    return re.findall(r"[^\W_]+", re.sub(r"['’®™]", "", text.lower()))


def stem(word: str) -> str:
    """Drop a plural ending and merge everyday synonyms."""
    if len(word) > 4 and word.endswith("ies"):
        word = word[:-3] + "y"
    elif len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes")):
        word = word[:-2]
    elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return _SAME_THING.get(word, word)


def barcodes(text: str) -> list[str]:
    """Return 8 to 14 digit codes without leading zeros."""
    runs = re.findall(r"(?<![\w-])\d(?:[ -]?\d){7,13}(?![\w-])", text)
    return [re.sub(r"\D", "", run).lstrip("0") for run in runs]


def _is_size(token: str) -> bool:
    return bool(_UNITS.fullmatch(re.sub(r"[-/.]", "", token).lower()))


def model_codes(text: str) -> set[str]:
    """Return anything that could be a model number, letters and digits only."""
    tokens = re.findall(r"[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*", text)
    # "CR 100" may be how someone typed CR-100, so neighbours are joined too.
    # "Safety 1st" and "crib 5lb" are not codes, so sizes stay on their own.
    joined = [
        a + b
        for a, b in zip(tokens, tokens[1:], strict=False)
        if a.isalpha() != b.isalpha() and not (_is_size(a) or _is_size(b))
    ]
    codes = set()
    for token in tokens + joined:
        code = re.sub(r"[^A-Za-z0-9]", "", token).upper()
        is_year = re.fullmatch(r"(?:19|20)\d\d", code)
        if (
            len(code) >= 3
            and re.search(r"\d", code)
            and not is_year
            and not _UNITS.fullmatch(code.lower())
        ):
            codes.add(code)
    return codes


def code_parts(text: str) -> list[str]:
    """Return the words inside anything written like a code, such as ZX-1005."""
    tokens = re.findall(r"[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*", text)
    return [word for token in tokens if re.search(r"\d", token) for word in words(token)]


def is_typo(typed: str, real: str) -> bool:
    """True if one letter was added, dropped, changed, or swapped with the next.

    Short words are excluded, since one letter turns them into another word.
    """
    if typed == real or min(len(typed), len(real)) < 5 or abs(len(typed) - len(real)) > 1:
        return False
    start = 0
    while start < min(len(typed), len(real)) and typed[start] == real[start]:
        start += 1
    a, b = typed[start:], real[start:]
    return a[1:] == b[1:] or a[1:] == b or a == b[1:] or (a[:2] == b[1::-1] and a[2:] == b[2:])
