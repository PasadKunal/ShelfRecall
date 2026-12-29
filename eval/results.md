# Results

Ranges in brackets show where the true rate plausibly falls (95% interval).
The lines were written by the project, not by real users. See
[how they were written](README.md#how-the-lines-were-written).

## Current scores, December 28, 2026

The matcher from commit `377d01e`, with 10,144 CPSC, 1,049 FDA, 333 USDA and 253 NHTSA
notices, all searched together. Household goods use the [new final
test](README.md#the-new-final-test), scored once. The others use their first final half.

| Final test | Household goods (CPSC) | Food, medicine, cosmetics (FDA) | Meat, poultry, eggs (USDA) | Car seats (NHTSA) |
| --- | --- | --- | --- | --- |
| Catch rate | 72 of 100 (63% to 80%) | 33 of 40 (68% to 91%) | 35 of 40 (74% to 95%) | 27 of 30 (74% to 97%) |
| Precision of "Likely match" | 17 of 18 (74% to 99%) | 2 of 2 | 1 of 1 | 7 of 7 (65% to 100%) |
| False flags, similar products | 17 of 100 (11% to 26%) | 4 of 40 (4% to 23%) | 11 of 40 (16% to 43%) | 3 of 30 (3% to 26%) |
| False flags, unrelated items | 0 of 100 (0% to 4%) | not in this set | not in this set | not in this set |
| False flags, everyday items | not in this set | 0 of 40 (0% to 9%) | 4 of 40 (4% to 23%) | 0 of 15 (0% to 20%) |
| Missed, but asked for more detail | 8 of 28 | 2 of 7 | 3 of 5 | 0 of 3 |

| Tuning half | Household goods | FDA | USDA | Car seats |
| --- | --- | --- | --- | --- |
| Catch rate | 77 of 100 | 31 of 40 | 39 of 40 | 27 of 30 |
| False flags, similar products | 17 of 100 | 2 of 40 | 4 of 40 | 5 of 30 |
| False flags, unrelated items | 2 of 50 | not in this set | not in this set | not in this set |
| False flags, everyday items | 2 of 94 | 0 of 40 | 2 of 40 | 0 of 15 |
| Missed, but asked for more detail | 19 of 23 | 5 of 9 | 0 of 1 | 0 of 3 |

Household goods by how the line was typed:

| Style | New final test | Old final half |
| --- | --- | --- |
| With a model number | 12 of 12 | 14 of 14 |
| Brand and product | 46 of 57 | 47 of 52 |
| Brand with a typo | 7 of 10 | 11 of 13 |
| No brand | 7 of 21 | 8 of 21 |

The catch rate goal of 95% is still not met for any of them.

**How independent these are.** The FDA and car seat final halves were first scored after
the rules were fixed. After that, one more bug was found on the live site and fixed (see
below), and all four were scored again. The USDA half had been scored several times before, so read it as a check that nothing
broke. The new household test was written after the rules were fixed, committed in
`57f088e` and then scored once. Nothing was changed because of it.

Car seats look best, but they are also the easiest: there are few notices, and they name
the model plainly. A few brands make most car seats, so the same brands appear in both
halves. By style, the final half caught 21 of 21 with a brand, 1 of 2 with a typo and
5 of 7 without a brand. Every line was written by the project, with the notices at
hand.

### The new final test scored lower

The same matcher caught 72 of 100 on the new household test and 80 of 100 on the old final
half. With 100 lines each, a gap of 8 can be luck. But the old half had been scored many
times while the matcher changed, so its score may also have been too kind. We use the
lower, newer one.

| Household goods | New final test | Old final half |
| --- | --- | --- |
| Catch rate | 72 of 100 | 80 of 100 |
| Right "Likely match" answers | 17 of 18 | 14 of 14 |
| False flags, similar products | 17 of 100 | 19 of 100 |
| False flags, unrelated and everyday items | 0 of 100 | 0 of 144 |
| Missed, but asked for more detail | 8 of 28 | 9 of 20 |

The other 20 misses got "No match found", the dangerous kind. We haven't read any of the
misses, so we can't say what caused them.

### Known brands and typos

Added on December 28, 2026, in `39a39e1` and `377d01e`. We grouped the misses in the
tuning half by cause and fixed three:

- A brand named only in the notice's text, as in "sold under the Betty Blue brand name".
- A typo in an ordinary word, such as "batery".
- "Childrens place" typed for The Children's Place.

| Catches | Tuning before | Tuning after | Final before | Final after |
| --- | --- | --- | --- | --- |
| Household goods | 72 | 77 | 79 | 80 |
| FDA | 31 | 31 | 33 | 33 |
| USDA | 38 | 39 | 35 | 35 |
| Car seats | 26 | 27 | 27 | 27 |

No set has more false flags than before. But the gain on the final half is one catch, not
seven. The fixes were made for misses we had read, so the tuning half flatters them. In
the USDA final half one line was gained and another lost. We didn't read either.

The household final half had been scored many times by then, so new lines were written.

### Meaning search didn't earn its place

We tried comparing meanings with small language models (potion-base-8M and
bge-small-en-v1.5), on the tuning half only. The right notice was in the top 5 for 13 of
the 28 household misses. But ordinary items scored as high as recalled ones, so a score
couldn't tell them apart. Comparing only notices of the same brand would have caught about
3 more items and wrongly flagged about 7, such as "granola bars". It was left out.

### "Need more detail"

Added on December 28, 2026. A line such as "white dishwasher" used to get "No match
found" with a small hint, although it could be any of dozens of recalled products. It now
gets its own answer. This doesn't find anything new: such a line still counts as missed,
and the catch rate and false flags are the same as before.

What it changes is how many misses look like an all-clear. In the household final half
that went from 21 to 12 when it was added. The tuning half did better, 28 to 7, partly because more of its
misses have no brand.

It can also ask when a brand was typed, if we don't know the brand and its name is made
of ordinary words, such as Dove. In the household tuning half that happened for 10 of 100
similar products.

### Names that looked like model numbers

The car seat tuning half first gave 4 wrong "Likely match" answers out of 14. "Safety 1st"
was read as model number SAFETY1ST, so any Safety 1st product was a "Likely match" for any
Safety 1st notice. "3-in-1" had the same problem. Names, sizes and words like "1st" no
longer count as model numbers.

A check of the live site then found "britax b-safe gen 2" as a "Likely match" for bicycle
pedals, because a notice lists "Gen" as a brand. A brand followed by a small number no
longer counts as its model.

Together these changed the final half for household goods: wrong "Likely match" answers
went from 3 to 1, right ones from 14 to 13, and similar products flagged from 20 to 19.
The catch rate stayed at 79 of 100, and the totals for the other three did not change.

An earlier version of this page said the household scores had not changed. That was
wrong: the comparison had read the same file twice.

### A bug these scores uncovered

The USDA final half gave 31 of 40 in one run and 32 in another, with the same code and data.
When a misspelled word was close to several brands, the matcher used whichever one the
database returned first, and that order can change after a reload. The same list could
get a different answer. It now takes the closest spelling, then the alphabet. The
scores are the same under different query plans, and a test checks that.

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
