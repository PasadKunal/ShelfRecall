"""Pick 100 recalls for a new final test, and how each one should be typed.

Usage: python eval/pick_new_final.py

A plain random sample of the CPSC recalls that aren't in picks.csv, with the same mix of
years. Writes final2_picks.csv and never overwrites it.
"""

import csv
import os

import psycopg
import pick_recalls
from pick_recalls import ERAS, FOLDER, LOCAL_DATABASE, Recall, era, read_recalls, write_csv

# Of every 100 lines. The same guess at how people type as in the first test.
STYLES = {"model": 25, "brand": 45, "typo": 10, "nobrand": 20}


def shuffle_key(text: str) -> str:
    """A different order from the first pick."""
    return pick_recalls.shuffle_key(f"final2:{text}")


def pick_new(recalls: list[Recall], used: set[str]) -> list[Recall]:
    shuffled = sorted(recalls, key=lambda recall: shuffle_key(recall.number))
    chosen: list[Recall] = []
    for start, wanted in ERAS.items():
        unused = [r for r in shuffled if era(r.year) == start and r.number not in used]
        if len(unused) < wanted:
            raise ValueError(f"Not enough recalls from {start}")
        chosen += unused[:wanted]
    return sorted(chosen, key=lambda recall: shuffle_key(recall.number))


def pick_styles(recalls: list[Recall]) -> dict[str, str]:
    """Shuffled again, so the style has nothing to do with the order above."""
    order = sorted(recalls, key=lambda recall: shuffle_key(f"style:{recall.number}"))
    styles = [style for style, count in STYLES.items() for _ in range(count)]
    return dict(zip((recall.number for recall in order), styles, strict=True))


def main() -> None:
    path = FOLDER / "final2_picks.csv"
    if path.exists():
        raise SystemExit("final2_picks.csv is already there, so nothing was changed.")
    with (FOLDER / "picks.csv").open(encoding="utf-8-sig", newline="") as file:
        used = {row["recall_number"] for row in csv.DictReader(file)}
    with psycopg.connect(os.environ.get("DATABASE_URL") or LOCAL_DATABASE) as connection:
        recalls = pick_new(read_recalls(connection), used)
    styles = pick_styles(recalls)
    rows = [
        [f"G{index:03}", recall.number, recall.year, styles[recall.number],
         min(recall.products, key=shuffle_key)]
        for index, recall in enumerate(recalls, start=1)
    ]
    write_csv(path, ["id", "recall_number", "year", "style", "product"], rows)
    print(f"Picked {len(rows)} recalls.")


if __name__ == "__main__":
    main()
