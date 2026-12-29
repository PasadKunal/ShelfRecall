from collections import Counter

from pick_new_final import STYLES, pick_new, pick_styles
from pick_recalls import ERAS, Recall, era


def test_new_picks_are_unused_with_the_right_mix():
    recalls = [
        Recall(f"{year}-{n}", year, ("Crib",), frozenset())
        for year in (1985, 2005, 2015, 2025)
        for n in range(100)
    ]
    used = {f"1985-{n}" for n in range(80)}
    chosen = pick_new(recalls, used)
    assert not {recall.number for recall in chosen} & used
    assert Counter(era(recall.year) for recall in chosen) == ERAS
    assert Counter(pick_styles(chosen).values()) == STYLES
