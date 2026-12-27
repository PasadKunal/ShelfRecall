import random

import pytest
from pick_recalls import ERAS, Recall, era, pick, write_csv


def recall(number, year, brands):
    return Recall(str(number), year, "", "", "", ("Crib",), frozenset(brands))


@pytest.fixture
def recalls():
    return [
        recall(f"{year}-{n}", year, {f"brand{n % 150}"})
        for year in (1985, 2005, 2015, 2025)
        for n in range(300)
    ]


def test_halves_have_the_right_mix_and_share_nothing(recalls):
    halves = pick(recalls)
    for chosen in halves.values():
        counts = {start: sum(era(r.year) == start for r in chosen) for start in ERAS}
        assert counts == ERAS
    final, tuning = halves["final"], halves["tuning"]
    assert not {r.number for r in final} & {r.number for r in tuning}
    assert not frozenset().union(*(r.brands for r in final)) & frozenset().union(
        *(r.brands for r in tuning)
    )


def test_order_of_the_data_does_not_matter(recalls):
    shuffled = random.Random(1).sample(recalls, len(recalls))
    assert pick(shuffled) == pick(recalls)


def test_finished_sheets_are_never_overwritten(tmp_path):
    path = tmp_path / "sheet.csv"
    path.write_text("my work")
    with pytest.raises(FileExistsError):
        write_csv(path, ["id"], [])
    assert path.read_text() == "my work"
