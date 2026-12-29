"""Score the matcher on the test set.

Usage: python eval/score.py tuning [--set usda] [--misses]
       python eval/score.py final [--set usda]
       python eval/score.py final2

The sets are household goods (cpsc, the default), meat, poultry and eggs (usda),
other food, medicine and cosmetics (fda), and child car seats (nhtsa). final2 is the
newer final test, for household goods only.

Needs the api package installed and the local database loaded.
"""

import argparse
import csv
import os
from collections import defaultdict
from dataclasses import dataclass
from math import sqrt
from pathlib import Path

import psycopg
from shelfrecall_api.check import LOCAL_DATABASE
from shelfrecall_api.matcher import Answer, Result, check_item

FOLDER = Path(__file__).parent
LINES = FOLDER / "lines.csv"
# Added later, see results.md. None of these is a recalled product.
EVERYDAY = FOLDER / "everyday.csv"
FINAL2 = FOLDER / "final2.csv"


@dataclass(frozen=True)
class Line:
    id: str
    half: str
    type: str
    style: str
    text: str
    recall_number: str


@dataclass(frozen=True)
class Rate:
    hits: int
    total: int

    def __str__(self) -> str:
        if not self.total:
            return "no lines"
        low, high = self.interval()
        return (
            f"{self.hits / self.total:6.1%}  ({self.hits} of {self.total}, "
            f"likely between {low:.0%} and {high:.0%})"
        )

    def interval(self) -> tuple[float, float]:
        """95% Wilson interval: the range the true rate plausibly falls in."""
        z, n, p = 1.96, self.total, self.hits / self.total
        middle = p + z * z / (2 * n)
        spread = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        return max(0.0, (middle - spread) / (1 + z * z / n)), (middle + spread) / (1 + z * z / n)


def is_caught(line: Line, result: Result) -> bool:
    """The right notice has to be among those shown, not just any notice."""
    return line.recall_number in {match.recall_number for match in result.matches}


def is_flagged(result: Result) -> bool:
    return result.answer in (Answer.LIKELY, Answer.CHECK)


def is_right_likely(line: Line, result: Result) -> bool:
    """A "Likely match" is right when it points to the right notice."""
    return any(
        match.answer is Answer.LIKELY and match.recall_number == line.recall_number
        for match in result.matches
    )


def share(checks: list[bool]) -> Rate:
    return Rate(sum(checks), len(checks))


def measure(scored: list[tuple[Line, Result]]) -> dict[str, Rate]:
    groups: dict[str, list[tuple[Line, Result]]] = defaultdict(list)
    for line, result in scored:
        groups[line.type].append((line, result))
    recalled = groups["recalled"]
    likely = [(line, r) for line, r in scored if r.answer is Answer.LIKELY]

    rates = {
        "Catch rate": share([is_caught(*pair) for pair in recalled]),
        "Precision of Likely match": share([is_right_likely(*pair) for pair in likely]),
    }
    for kind in ("similar", "unrelated", "everyday"):
        flags = [is_flagged(result) for _, result in groups[kind]]
        rates[f"False flags, {kind}"] = share(flags)
    # Not caught, but the person is told that we couldn't check the item. The rest of
    # the misses are the dangerous kind.
    missed = [result for line, result in recalled if not is_caught(line, result)]
    rates["Missed, asked for detail"] = share([r.answer is Answer.DETAIL for r in missed])
    for style in ("model", "brand", "typo", "nobrand"):
        rates[f"Catch rate, {style}"] = share(
            [is_caught(line, result) for line, result in recalled if line.style == style]
        )
    return rates


def read_file(path: Path) -> list[Line]:
    with path.open(encoding="utf-8", newline="") as file:
        return [Line(**row) for row in csv.DictReader(file)]


def read_lines(name: str = "cpsc") -> list[Line]:
    if name != "cpsc":
        return read_file(FOLDER / f"{name}.csv")
    lines = read_file(LINES) + read_file(FINAL2)
    with EVERYDAY.open(encoding="utf-8", newline="") as file:
        for number, row in enumerate(csv.DictReader(file), start=1):
            lines.append(Line(f"E{number:03}", row["half"], "everyday", "", row["text"], ""))
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("half", choices=["tuning", "final", "final2"])
    parser.add_argument("--misses", action="store_true", help="show wrong answers")
    parser.add_argument("--set", choices=["cpsc", "usda", "fda", "nhtsa"], default="cpsc")
    args = parser.parse_args()
    # The household final half was retired when final2 replaced it.
    practice = args.half == "tuning" or (args.half == "final" and args.set == "cpsc")
    if args.misses and not practice:
        parser.error("Looking at misses in a final test would spoil it.")
    if args.half == "final2" and args.set != "cpsc":
        parser.error("final2 only has household goods.")

    lines = [line for line in read_lines(args.set) if line.half == args.half]
    url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE
    with psycopg.connect(url) as connection:
        (recalls,) = connection.execute("SELECT count(*) FROM recalls").fetchone()
        scored = [(line, check_item(connection, line.text)) for line in lines]

    print(f"{args.half} half: {len(lines)} lines against {recalls} recalls\n")
    for name, rate in measure(scored).items():
        print(f"{name:<27}{rate}")
    if args.misses:
        print()
        for line, result in scored:
            wrong = (
                not is_caught(line, result)
                if line.type == "recalled"
                else is_flagged(result)
            )
            if wrong:
                shown = result.matches[0].title[:70] if result.matches else ""
                print(f"{line.id:<8}{line.text:<44}{result.answer}  {shown}")


if __name__ == "__main__":
    main()
