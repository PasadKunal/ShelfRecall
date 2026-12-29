# Test set plan

Written on December 27, 2026, before any results existed. Changes to the rules
below should be explained here, with the date.

## What we measure

| Measure | Question it answers | Goal |
| --- | --- | --- |
| Catch rate | Of the recalled items, how many were flagged with the right notice? | 95% |
| Precision | When we say "Likely match", how often is that right? | 90% |
| False flags | Of the items that weren't recalled, how many were flagged at all? | Report it |

"Likely match" and "Check this" both count as flagged. A flag only counts as a
catch if the right notice is among those shown.

False flags matter because a matcher that answers "Check this" to everything
would have a perfect catch rate and be useless.

Goals are targets, not results. Every score is reported with its range of
uncertainty. For example, 95 caught out of 100 means a true rate of roughly 89%
to 98%.

## The 500 lines

| Type | Tuning | Final | Total |
| --- | --- | --- | --- |
| Recalled products, typed the way people write | 100 | 100 | 200 |
| Similar products that were not recalled | 100 | 100 | 200 |
| Unrelated items | 50 | 50 | 100 |

We look at the tuning half as often as we like. The final half is only run to
report a score. If we change the matcher because of a final result, that half is
no longer a fair test and we have to say so.

## Keeping it fair

- **Recalls are picked at random by a script**, with a fixed seed. Nobody chooses
  easy ones. The eras match the real data: 17% before 2000, 30% from the 2000s,
  29% from the 2010s and 24% since 2020.
- **All lines about one recall stay in the same half.** The final half is picked
  first, as a plain random sample. The tuning half then skips any recall that
  shares a brand with it, so tuning on a brand can't help the final score.
- **The writer doesn't run the matcher** on a line before it is final.
- **Lines without a brand stay in.** The matcher can't catch most of them, and
  leaving them out would hide that. They are also reported as their own group.
- **Every similar product is checked** against all CPSC notices. If it could be a
  recalled one, it is replaced.

## How the lines were written

Changed on December 27, 2026, before any scoring. The first plan was for people
who hadn't written the matching rules to type the final lines. That didn't
happen: **the lines were written by the project, not collected from real users**,
so the scores may be kinder than real life. To limit that:

- A script gave every recalled line a random style first: about 25% with a model
  number, 45% brand and product, 10% with a typo and 20% with no brand. When a
  product has no printed model number, the line uses brand and product instead.
  These shares are a guess at how people type, so scores are also shown per style.
- All 500 lines were committed before the matcher was run on any of them.
- Each similar product comes from the same brand as a recalled one, or is the
  same kind of product. Its brand and product were searched in all CPSC notices,
  and lines that fit a real recall were replaced. "Not recalled" means not found
  in CPSC data.

Lines from real thrift store or pantry lists would be a better test, and should
replace these when we can get them.

## Everyday items

Added on December 27, 2026, after the first improved matcher failed on unrelated
items. `everyday.csv` holds 188 ordinary items without a brand, split at random
into the two halves. [results.md](results.md) explains why they were needed.

## Meat, poultry and eggs

Added on December 27, 2026, with the USDA notices. `usda.csv` has 240 lines: 40
recalled products, 40 similar ones and 40 ordinary items without a brand in each half.
The recalls were picked at random, one per company, and the lines were committed
before they were scored. The similar products were searched in all USDA notices from
the last five years, and four that were or might be recalled were replaced. Score them
with `python eval/score.py tuning --set usda`.

## Other food, medicine and cosmetics

Added on December 27, 2026, with the FDA notices. `fda.csv` was made the same way as
`usda.csv`: 240 lines, picked at random with one recall per company, and committed
before scoring. One similar product turned out to be recalled and was replaced. Score
them with `python eval/score.py tuning --set fda`.

## Car seats

Added on December 27, 2026, with the NHTSA notices. `nhtsa.csv` has 150 lines: 30
recalled seats, 30 similar ones and 15 ordinary items without a brand in each half. The
recalls were picked at random from those since 2005 and committed before scoring. There
are too few brands to keep each one in a single half. Two similar seats turned out to be
recalled and were replaced. Score them with `python eval/score.py tuning --set nhtsa`.

## The new final test

Added on December 28, 2026. The household final half had been scored many times, so it was
no longer a fair test. `final2.csv` has 300 new lines: 100 recalled products, 100 similar
ones and 100 unrelated items. It only covers household goods, the set used the most.

- `pick_new_final.py` picked the recalls at random from those not in `picks.csv`, with the
  same mix of years, and gave each a style. The picks are in `final2_picks.csv`.
- 13 products meant to have a model number don't have one printed, so those lines use brand
  and product. One product meant to have a brand has none.
- The similar products were searched in all CPSC notices, and 16 that were or might be
  recalled were replaced.
- No line repeats one from an earlier test, but some brands appear in both.
- The lines were committed before the matcher was run on any of them.
- **The writer had the notices at hand and knew how the matcher works.** That can make a
  line easier without meaning to. Lines from real people would still be better.

Score it with `python eval/score.py final2`. It follows the rules of a final half: only
totals, and a change made because of its result has to be explained in the results. That
has happened [once](results.md#other-names-and-a-rule-that-didnt-hold-up).

**The old household final half is retired.** From December 28, 2026 its misses may be read
and used to improve the matcher, like the tuning half, so its scores no longer count as a
fair test. The final halves for FDA, USDA and car seats are still off limits.

## Files

- `pick_recalls.py` chose the recalls, recorded in `picks.csv`.
- `lines.csv` holds the 500 lines. `recall_number` is the right notice, and is
  empty when the product wasn't recalled.
- `everyday.csv`, `usda.csv`, `fda.csv`, `nhtsa.csv` and `final2.csv` hold the items described above.
- `score.py` prints the scores: `python eval/score.py tuning --misses`. It won't
  list misses for a final test that is still in use.

## Order of work

1. Script that picks the recalls and splits them.
2. Write and check the lines.
3. Scoring script: one command prints all three measures.
4. Score the Stage 1 matcher, unchanged. That is the baseline.
5. Improve it using the tuning half only.
6. Score the final half and publish the accuracy page.
