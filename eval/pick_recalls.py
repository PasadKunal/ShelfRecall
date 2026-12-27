"""Pick 200 recalls at random for the test set, 100 for each half.

Usage: python eval/pick_recalls.py

Writes picks.csv, the record of what was chosen, and one sheet per half to type
lines into. It never overwrites them, so finished work can't be lost.
"""

import csv
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import psycopg

LOCAL_DATABASE = "postgresql://shelfrecall:shelfrecall@127.0.0.1:5432/shelfrecall"
FOLDER = Path(__file__).parent
SEED = "shelfrecall-1"

# First year of each era, and how many of every 100 picks come from it. The
# shares match all CPSC recalls.
ERAS = {1973: 17, 2000: 30, 2010: 29, 2020: 24}


@dataclass(frozen=True)
class Recall:
    number: str
    year: int
    title: str
    description: str
    url: str
    products: tuple[str, ...]
    brands: frozenset[str]


def shuffle_key(text: str) -> str:
    """A fixed random order that new recalls don't disturb."""
    return hashlib.sha256(f"{SEED}:{text}".encode()).hexdigest()


def era(year: int) -> int:
    return max(start for start in ERAS if start <= year)


def pick(recalls: list[Recall]) -> dict[str, list[Recall]]:
    """Choose both halves. No brand appears in both of them.

    The final half is chosen first, so it is a plain random sample. The tuning
    half then skips anything that shares a brand with it.
    """
    shuffled = sorted(recalls, key=lambda recall: shuffle_key(recall.number))
    halves: dict[str, list[Recall]] = {}
    used_numbers: set[str] = set()
    used_brands: set[str] = set()
    for half in ("final", "tuning"):
        chosen: list[Recall] = []
        for start, wanted in ERAS.items():
            available = [
                recall
                for recall in shuffled
                if era(recall.year) == start
                and recall.number not in used_numbers
                and not recall.brands & used_brands
            ]
            if len(available) < wanted:
                raise ValueError(f"Not enough recalls from {start} for the {half} half")
            chosen += available[:wanted]
        halves[half] = sorted(chosen, key=lambda recall: shuffle_key(recall.number))
        used_numbers |= {recall.number for recall in chosen}
        used_brands = used_brands.union(*(recall.brands for recall in chosen))
    return halves


def read_recalls(connection: psycopg.Connection) -> list[Recall]:
    rows = connection.execute(
        """
        SELECT r.recall_number, extract(year FROM r.recall_date)::int, r.title,
               r.description, r.url,
               ARRAY(SELECT name FROM recalled_products p
                     WHERE p.recall_id = r.id ORDER BY name),
               ARRAY(SELECT brand FROM recall_brands b WHERE b.recall_id = r.id)
        FROM recalls r WHERE r.source = 'cpsc'
        """
    )
    return [Recall(*row[:5], tuple(row[5]), frozenset(row[6])) for row in rows]


def shorten(text: str, limit: int = 500) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " ..."


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    # The utf-8-sig mark makes Excel read accents and quotes correctly.
    with path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    picks_file = FOLDER / "picks.csv"
    sheets = {half: FOLDER / f"{half}_recalled.csv" for half in ("final", "tuning")}
    existing = [path.name for path in (picks_file, *sheets.values()) if path.exists()]
    if existing:
        raise SystemExit(f"Already there, so nothing was changed: {', '.join(existing)}")

    url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE
    with psycopg.connect(url) as connection:
        halves = pick(read_recalls(connection))

    picks = []
    for half, recalls in halves.items():
        rows = []
        for index, recall in enumerate(recalls, start=1):
            # Spreadsheets turn recall number 07176 into 7176, so the sheet uses
            # its own IDs and picks.csv links them to the notices.
            line_id = f"{half[0].upper()}{index:03}"
            product = min(recall.products, key=shuffle_key)
            picks.append([line_id, half, recall.number, recall.year, product])
            rows.append(
                [line_id, "", product, recall.title, shorten(recall.description), recall.url]
            )
        write_csv(
            sheets[half],
            ["id", "what_you_would_type", "product", "title", "description", "link"],
            rows,
        )
    write_csv(picks_file, ["id", "half", "recall_number", "year", "product"], picks)
    print(f"Picked {len(picks)} recalls. Fill in {sheets['final'].name}.")


if __name__ == "__main__":
    main()
