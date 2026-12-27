# 3. Weigh rare words more, and ask for more proof without a brand

Date: 2026-12-27

Replaces the "Brand and product type" and "Product type only" rows of
[decision 2](0002-matching-rules.md). Barcodes and model numbers work as before.

## Decision

Each notice gets a fit from 0 to 1: how much of the typed line it covers. Rare
words count more than common ones, and words found only in the description count
for half.

| What agrees with the notice | Answer |
| --- | --- |
| Brand, a product word, and a fit of 0.6 | Check this |
| No brand, three product words, and a fit of 0.75 | Check this |
| No brand, but more than 40 notices fit | No match found, and we ask for the brand |

A case, filter or other accessory is only flagged by "Check this" if the notice
mentions that accessory. Colors, sizes and materials don't count as product words.

## Why three words

With two, 40 of 94 everyday items were flagged, such as "computer keyboard" for a
scanner recall. With three it was 4 of 94, and the catch rate went from 76% to 72%.
People stop reading warnings that are usually wrong, so we took the trade.

## Meaning search was tested and left out

We compared rare words with a small meaning model (potion-base-8M) on the 31 tuning
lines without a brand. The right notice was in the top five for 22 lines with rare
words, 19 with the model and 21 with both. It would add a dependency for no gain.
A larger model might do better.

## Known weak spots

- Most items typed without a brand are still missed: 14 of 21 in the final half.
- Similar products from a recalled brand are still flagged about one time in five.
- A few ordinary words, such as "noodle", are still taken for brands.

All scores are in [eval/results.md](../../eval/results.md).
