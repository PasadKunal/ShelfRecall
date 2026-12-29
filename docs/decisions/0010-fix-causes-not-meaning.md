# 10. Fix the causes of misses instead of adding meaning search

Date: 2026-12-28

## Decision

The matcher still compares words, brands and codes. It doesn't use a language model.
Three causes of misses were fixed instead:

- **Brands named only in the text.** Two capitalized words count as a brand if the notice
  has the word "brand" next to them. One word counts if it is a brand we already know. This
  is weaker evidence than a brand in the title, so two product words have to match too.
- **Typos in ordinary words.** An unknown word of six or more letters is corrected if it is
  one letter off a word the notices use. Short words are left alone, because "linge", from
  the brand La Linge, is one letter from "hinge".
- **"The" in a name.** "Childrens place" now finds The Children's Place.

## Why not meaning search

The roadmap planned it for lines such as "moulinex juicer", where the notice says "juice
extractors". We set a rule first: a change has to catch more without raising false flags.
Meaning search didn't pass, even within a single brand. The numbers are in
[the results](../../eval/results.md#meaning-search-didnt-earn-its-place).

It may still be useful for showing recalls of similar products under "Need more detail",
where a wrong suggestion does less harm than a wrong flag.
