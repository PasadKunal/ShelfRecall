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
- **Every similar product is checked by hand** against CPSC. If it can't be
  confirmed as not recalled, it is replaced.

## Who writes what

The final recalled lines are written by people who didn't write the matching
rules, or at least before they look at its answers. The tuning lines can be
drafted by anyone, since their score is never reported as the result.

A good line is what someone would type while holding the item: a few words,
usually lowercase, sometimes misspelled, often with no model number.

## Filling in the sheets

`pick_recalls.py` chose the recalls and made `final_recalled.csv` and
`tuning_recalled.csv`. In the `what_you_would_type` column:

- Picture the item in your hands, with only its label to read. Type what you
  would type into the site.
- Vary it as people do. Leave out the model, or even the brand, when you think
  most people would.
- Don't copy the official product name, and don't fix honest typos.
- Don't try the line on the site first.
- Leave the other columns alone. The `id` links each line to its recall in
  `picks.csv`.

## File format

`lines.csv`, with one line per row:

| Column | Meaning |
| --- | --- |
| `text` | What was typed |
| `type` | `recalled`, `similar` or `unrelated` |
| `half` | `tuning` or `final` |
| `recall_numbers` | The right notices, separated by spaces. Empty if not recalled |
| `writer` | Initials, or `draft` |
| `note` | Why a similar product isn't covered, with a link |

## Order of work

1. Script that picks the recalls and splits them.
2. Write and check the lines.
3. Scoring script: one command prints all three measures.
4. Score the Stage 1 matcher, unchanged. That is the baseline.
5. Improve it using the tuning half only.
6. Score the final half and publish the accuracy page.
