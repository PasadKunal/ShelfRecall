"""Pull model numbers and barcodes out of recall descriptions.

CPSC leaves its model and barcode fields empty, so the free text is the only
place to find them.
"""

import re

# "model", "model number(s)", "SKU:", "item number" and similar. A colon may be
# followed by the value, or the value may come straight after the words.
_LABEL = re.compile(
    r"\b(?:models?|sku|item|style|part)\b"
    r"(?:\s+(?:numbers?|nos?\b\.?|#))?"
    r"\s*(?:[:#]\s*|(?:is|are)\s+)?[“\"]?",
    re.IGNORECASE,
)

# A code needs a digit. That keeps words such as "blade" from being picked up.
_CODE = re.compile(r"(?=[A-Za-z\-/.]*\d)[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*")
_SEPARATOR = re.compile(r"\s*(?:,\s*(?:and|or)\b|,|;|&|\band\b|\bor\b)\s*", re.IGNORECASE)

_UPC = re.compile(r"\b(?:UPC|barcode)s?\b[^0-9]{0,30}([\d][\d \-]{9,16}\d)", re.IGNORECASE)

_YEAR = re.compile(r"(?:19|20)\d{2}")


def extract_models(text: str) -> list[str]:
    """Return codes that follow a label like "model number", in reading order."""
    found: list[str] = []
    for label in _LABEL.finditer(text):
        position = label.end()
        while code := _CODE.match(text, position):
            value = code.group()
            if len(value) >= 3 and not _YEAR.fullmatch(value) and value not in found:
                found.append(value)
            separator = _SEPARATOR.match(text, code.end())
            if not separator:
                break
            position = separator.end()
    return found


def extract_upcs(text: str) -> list[str]:
    """Return 12 to 14 digit barcodes that follow the word UPC or barcode."""
    found: list[str] = []
    for match in _UPC.finditer(text):
        digits = re.sub(r"\D", "", match.group(1))
        if 12 <= len(digits) <= 14 and digits not in found:
            found.append(digits)
    return found
