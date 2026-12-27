# 5. Add FDA's public notices, not openFDA

Date: 2026-12-27

## Decision

We load the table on FDA's
[public recall page](https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts):
food, medicine, supplements, cosmetics, medical devices and pet food from the last five
years.

## Why not openFDA

It has more recalls, but its own terms say not to use it to alert the public. The
public page is meant for consumers, and every row links to the notice.

The page doesn't include every FDA recall, only those announced to the public. The site
says so and links to FDA's enforcement reports for the rest.

## How it is downloaded

The news feed holds only 20 notices, and the page's Excel file has no links. So we ask
for the table itself, 100 rows at a time, the way the page does.

FDA's `robots.txt` asks for 30 seconds between requests, and we wait that long. The
daily update needs one or two requests. The full list, on Sundays, takes about six
minutes.

This address isn't a documented API and may change. If it does, FDA fails on its own,
the other sources still update, and the site shows the older date.

## Differences from the other sources

- FDA names the brand and the company, so they are not guessed from capital letters.
- The notices have no number. The last part of their web address is used instead.
- The table has no title, so ours is the brand, the product and the reason.
- We only read the table. Lot codes and barcodes are in the notice itself, so people
  have to open it to compare them.
