# 11. Show a brand's recalls rather than hide them

Date: 2026-12-28

## Decision

If the brand and at least one product word match, the notice is shown, even when the item
may be an accessory. "Schwinn bike bell" still shows Schwinn bike recalls as "Check this".

## Why

We tried hiding a notice that never mentions the item's main word, here "bell". Wrong flags
on similar household products fell from 17 to 7 of 100. But on lines we hadn't studied, it
also hid real recalls of household goods, food and medicine. People often use a different
word than the notice does.

An extra flag costs someone a minute. "No match found" on a recalled item can hurt them.
The numbers are in [the results](../../eval/results.md#other-names-and-a-rule-that-didnt-hold-up).

The short list of accessory words, such as "case" and "cover", stays.
