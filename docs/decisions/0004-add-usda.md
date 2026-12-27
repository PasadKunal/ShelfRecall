# 4. Add USDA notices from the last five years

Date: 2026-12-27

## Decision

We load recalls and public health alerts for meat, poultry and egg products from
USDA's Food Safety and Inspection Service (FSIS), in English only. Notices older than
five years are left out.

## Why five years

An old crib may still be in use. Chicken from 2015 is not. Five years is about as long
as canned meat keeps, and showing older notices would bury the useful ones. Frozen
meat kept longer than that would be missed, and the site says which years it covers.

## Why alerts as well as recalls

USDA issues an alert instead of a recall when the product is no longer sold. It can
still be in someone's freezer or on a pantry shelf.

## Differences from CPSC

- Food has lot codes and dates, not model numbers, so most answers are "Check this".
  Someone has to compare the code on the package with the notice.
- Labels are written in capitals, which made words such as "wings" look like brands.
  A list of food words fixes that, for USDA notices only.
- Some large recalls only list their products in a separate file. We don't read those
  files, so such a notice is matched on its title and text alone.

## If USDA stops answering

Its server refuses some programs, including `curl`. It answers our fetcher, also from
GitHub's servers. Each source is loaded separately: if one fails, the others are still
updated, the run is marked as failed, and the site shows the older date.
