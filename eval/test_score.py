import csv
from collections import Counter
from datetime import date

import pytest
from score import FINAL2, FOLDER, LINES, Line, Rate, measure, read_file
from shelfrecall_api.matcher import Answer, Match, Result


def line(type_, number="", style=""):
    return Line("1", "tuning", type_, style, "crib", number)


def result(answer, *numbers):
    matches = [Match(answer, n, "", "", date(2026, 1, 1), [], 0, 0) for n in numbers]
    return Result("crib", answer, matches)


def test_measures():
    rates = measure(
        [
            (line("recalled", "A", "model"), result(Answer.LIKELY, "A")),
            (line("recalled", "B", "brand"), result(Answer.CHECK, "X", "B")),
            # Flagged, but with the wrong notice, so neither a catch nor right.
            (line("recalled", "C", "brand"), result(Answer.LIKELY, "X")),
            (line("similar"), result(Answer.CHECK, "X")),
            (line("unrelated"), result(Answer.NONE)),
        ]
    )
    assert rates["Catch rate"] == Rate(2, 3)
    assert rates["Precision of Likely match"] == Rate(1, 2)
    assert rates["False flags, similar"] == Rate(1, 1)
    assert rates["False flags, unrelated"] == Rate(0, 1)
    assert rates["Catch rate, brand"] == Rate(1, 2)


def test_interval():
    low, high = Rate(95, 100).interval()
    assert (low, high) == pytest.approx((0.888, 0.978), abs=0.001)


def test_the_test_set_is_complete():
    lines = read_file(LINES)
    counts = Counter((line.half, line.type) for line in lines)
    for half in ("tuning", "final"):
        assert counts[half, "recalled"] == 100
        assert counts[half, "similar"] == 100
        assert counts[half, "unrelated"] == 50
    assert len({line.text for line in lines}) == 500
    assert all(bool(line.recall_number) == (line.type == "recalled") for line in lines)


def test_the_new_final_test_is_complete_and_new():
    lines = read_file(FINAL2)
    assert Counter(line.type for line in lines) == {
        "recalled": 100,
        "similar": 100,
        "unrelated": 100,
    }
    assert {line.half for line in lines} == {"final2"}
    assert all(bool(line.recall_number) == (line.type == "recalled") for line in lines)

    with (FOLDER / "final2_picks.csv").open(encoding="utf-8-sig", newline="") as file:
        picks = {f"{row['id']}-R": row["recall_number"] for row in csv.DictReader(file)}
    assert picks == {line.id: line.recall_number for line in lines if line.recall_number}

    # Nothing is reused from an earlier test.
    earlier: set[str] = set()
    for name in ("lines", "everyday", "usda", "fda", "nhtsa"):
        with (FOLDER / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            earlier |= {row["text"].lower() for row in csv.DictReader(file)}
    texts = {line.text.lower() for line in lines}
    assert len(texts) == 300
    assert not texts & earlier
