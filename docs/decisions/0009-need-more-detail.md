# 9. Say when an item is too vague to check

Date: 2026-12-28

## Decision

There is a fourth answer, "Need more detail". An item gets it, with a note on what to
add, when nothing matched and one of these is true:

- We can't tell the brand, as in "white dishwasher".
- Only a brand was typed, as in "graco".
- No brand was typed and more than 40 notices fit.

## Why

These lines used to get "No match found" and a small hint. But we hadn't ruled anything
out, and someone skimming a long list would read it as good news. "No match found" should
mean we could check the item.

## Words that are also brands

Bike, Olive and Gold are brands in one or two notices, so "olive oil" looked as if it
named a brand. When every word in a line is an ordinary one, a word now only counts as a
brand if it is the maker in at least 1 in 10 of the notices that use it. Chicco is the maker in 30%,
Bike in under 1%. "Apple juice" still counts as naming Apple, at 13%.

## What it doesn't do

It finds no extra recalls, and the scores still count these lines as missed. The next
step is to show recalls of similar products below the note.
