# Results

Ranges in brackets show where the true rate plausibly falls (95% interval).
The lines were written by the project, not by real users. See
[how they were written](README.md#how-the-lines-were-written).

## Meat, poultry and eggs, December 27, 2026

The second matcher after USDA was added: 333 USDA notices from the last five years,
next to the same 10,144 CPSC recalls.

| Measure | Tuning half | Final half |
| --- | --- | --- |
| Catch rate | 37 of 40 (80% to 97%) | 31 of 40 (62% to 88%) |
| Precision of "Likely match" | no such answers | 1 of 1 |
| False flags, similar products | 5 of 40 (5% to 26%) | 9 of 40 (12% to 38%) |
| False flags, everyday items | 2 of 40 (1% to 17%) | 4 of 40 (4% to 23%) |

Catch rate in the final half by how the line was typed: brand and product 18 of 20,
brand with a typo 6 of 11, no brand 7 of 9.

The final half was scored once, after the rules were fixed. It is clearly worse than
the tuning half, so the tuning numbers were flattering. Two things still make it kinder
than real life. The lines were written while looking at the notices, and the list of
food words that aren't brands was made from all USDA notices, not only the tuning ones.

Adding USDA changed nothing in the final half for household goods. In the tuning half
it added one false flag: "chicken noodle soup cans" now points to a real soup recall.

## Second matcher, December 27, 2026

Commit `88b41c5`, the same 10,144 recalls.

| Measure | Goal | Tuning half | Final half | Final half before |
| --- | --- | --- | --- | --- |
| Catch rate | 95% | 72% (63 to 80) | 76% (67 to 83) | 67% |
| Precision of "Likely match" | 90% | 100%, 7 of 7 (65 to 100) | 82%, 14 of 17 (59 to 94) | 82% |
| False flags, similar products | report | 15% (9 to 23) | 19% (13 to 28) | 30% |
| False flags, unrelated items | report | 0% (0 to 7) | 0% (0 to 7) | 2% |
| False flags, everyday items | report | 2% (1 to 7) | 0% (0 to 4) | not measured |

Catch rate by how the line was typed:

| Style | Tuning half | Final half | Final half before |
| --- | --- | --- | --- |
| With a model number | 6 of 6 | 12 of 14 | 12 of 14 |
| Brand and product | 46 of 55 | 46 of 52 | 39 of 52 |
| Brand with a typo | 7 of 8 | 11 of 13 | 12 of 13 |
| No brand | 13 of 31 | 7 of 21 | 4 of 21 |

It catches more and raises fewer false flags, but neither goal is met. About one
recalled item in four is still missed.

### The final half was used twice

The first try at this matcher (`08c300f`) looked good on the tuning half: 76%
caught and no unrelated items flagged. On the final half it caught 79% but
flagged 13 of the 50 unrelated items. That version was never released.

The final misses were not read. Instead we wrote 188 new everyday items, split
them at random, and committed them before scoring. The first try flagged 40 of the
94 in the tuning part. "Oil painting" pointed to a lighter fluid recall, because
two shared words were enough. The matcher now needs three.

So the final half influenced this version, and its numbers above are not a fully
independent test. The everyday items in the final half are: they were scored once,
after the matcher was finished. The next version needs new final lines.

## Baseline: the Stage 1 matcher, December 27, 2026

Commit `59376b0`, 10,144 CPSC recalls.

| Measure | Goal | Tuning half | Final half |
| --- | --- | --- | --- |
| Catch rate | 95% | 62% (52 to 71) | 67% (57 to 75) |
| Precision of "Likely match" | 90% | 100%, 7 of 7 (65 to 100) | 82%, 14 of 17 (59 to 94) |
| False flags, similar products | report | 25% (18 to 34) | 30% (22 to 40) |
| False flags, unrelated items | report | 2% (0 to 10) | 2% (0 to 10) |

Catch rate by how the line was typed:

| Style | Tuning half | Final half |
| --- | --- | --- |
| With a model number | 5 of 6 | 12 of 14 |
| Brand and product | 45 of 55 | 39 of 52 |
| Brand with a typo | 8 of 8 | 12 of 13 |
| No brand | 4 of 31 | 4 of 21 |

Neither goal is met. Lines without a brand are the biggest gap: they account for
27 of the 38 misses in the tuning half.

Only totals were looked at for the final half. Its misses were not read.
