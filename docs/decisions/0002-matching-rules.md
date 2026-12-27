# 2. Check the brand separately, and use plain rules

Date: 2026-12-27

Partly replaced by [decision 3](0003-match-on-rare-words.md).

## Decision

| What agrees with the notice | Answer |
| --- | --- |
| Barcode | Likely match |
| Model, plus brand or product type | Likely match |
| Brand and product type | Check this |
| Product type only | No match found, and we ask for the brand |
| Brand only | No match found |

If someone types a model that isn't in the notice, the answer stays "Check this".
Our list of model numbers is incomplete, so a difference proves nothing.

## Why not compare whole lines by spelling

We tried it. For "grako baby seat" the best result was a Bumbo seat at 0.56,
while the best Graco product scored 0.42. The ordinary words outweighed the brand.

## How brands are found

CPSC has no brand field. Notices write ordinary words in lowercase and names with
a capital, so a word that is almost never lowercase is treated as a name. Company
names are also read from the title, to catch brands made of ordinary words such
as Old Navy. A brand may be one letter off if it has five or more letters.

## Known weak spots

- An item with no brand and no model is never flagged, even if it was recalled.
- A few hundred notices have no brand we can find. Only a barcode or model
  reaches those.
- Product words must match apart from plurals, typos and a short synonym list.
  "Baby monitor" and "nursery camera" don't match yet.
- Big brands with many recalls produce a lot of "Check this" answers.

The rules have only been tried on a handful of lines. The test set in the next
stage will show how good they are.
