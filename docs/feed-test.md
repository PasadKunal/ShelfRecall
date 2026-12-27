# Feed test results

Run on December 27, 2026 with:

```bash
python -m shelfrecall_fetchers.feed_test --days 90
```

| Source | Automated download | Records seen | Result |
| --- | --- | --- | --- |
| CPSC | Works | 117 in 90 days | Use first |
| USDA FSIS | Works from Python, refuses `curl` | 2,040 since 2014 | Use, but expect it to break |
| FDA notices | Works | 20, the length of the feed | Use, and poll daily |
| NHTSA | Works | 5 for one test vehicle | Reachable only; bulk file not tested |

## CPSC

| Field | Recalls that have it (of 117) |
| --- | --- |
| Barcode field | 0 |
| Barcode found in the text | 2 |
| Model field | 0 |
| Model found in the text | 56 |
| Manufacturer | 20 |
| Product name, date, link | 117 |

Barcodes can't be the main way to match CPSC recalls. Model numbers can be
recovered for about half. Another 21 descriptions use the word "model" but the
extractor finds nothing; some of those name a model year or a series rather than
a number. The extracted codes have not been checked by hand yet, so 56 is a count
of recalls with a hit, not an accuracy figure.

There is no separate brand field. Brand has to come from the product name, title
or company names.

## USDA FSIS

Of the 2,040 records, 1,251 are English and 789 are Spanish. Keep one language
before counting or matching. Only 1,187 have the product items field filled in;
almost all have a summary. The full download is about 13 MB.

The server returned 403 to `curl` and 200 to our Python client, with the same
user agent. If it starts refusing the fetcher, we drop the source and say so.

## FDA

The news feed holds only the latest 20 notices, so older ones need another
source. It does not cover every FDA recall, and the site has to say that.
openFDA is not used, because its terms say not to use it for public alerts.

## Still to do

- Test the NHTSA bulk file that includes car seats.
- Measure how often each feed changes.
- Hand-check a sample of extracted model numbers.
- Talk to three to five pantries, thrift stores or daycares.
