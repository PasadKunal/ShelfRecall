# Results

Ranges in brackets show where the true rate plausibly falls (95% interval).
The lines were written by the project, not by real users. See
[how they were written](README.md#how-the-lines-were-written).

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
