# ShelfRecall

Paste a list of items and find out whether any of them has been recalled.

**[Try it live](https://shelfrecall.vercel.app)**. The first check can take about a minute
if nobody has used it recently.

![Results for four items: a likely match for a DeWalt charger, a possible match for a Moulinex juicer, a dishwasher that needs more detail, and an item with no match](docs/images/results.png)

## Why

Food pantries, thrift stores and daycares handle donated and used goods. They have no
purchase records, so a manufacturer can't tell them about a recall. Looking up every item by
hand, on four agency websites, isn't realistic.

ShelfRecall checks up to 1,000 items at once against about 11,800 official U.S. notices:

| Agency | Covers |
| --- | --- |
| CPSC | Household goods, toys, furniture and appliances, since 1973 |
| FDA | Public notices for food, medicine and cosmetics, last five years |
| USDA | Meat, poultry and eggs, last five years |
| NHTSA | Child car seats |

## What it does

- **Checks a pasted list or a spreadsheet.** The file is read in the browser and never
  uploaded.
- **Copes with how people type:** misspelled brands ("grako"), missing model numbers, and
  other names for the same thing ("juicer" for "juice extractor").
- **Checks saved lists again every day** and can send one email when something new matches.
  People sign in with an emailed link, so there are no passwords.
- **Says when it can't tell.** "White dishwasher" gets "Need more detail", because "no match"
  would sound like an all-clear.

## How well it works

Measured on test items that weren't used to write the matching rules:

| Recalled products found | Score | True rate, 95% interval |
| --- | --- | --- |
| Household goods | 74 of 100 | 65% to 82% |
| Food, medicine, cosmetics | 33 of 40 | 68% to 91% |
| Meat, poultry, eggs | 35 of 40 | 74% to 95% |
| Child car seats | 27 of 30 | 74% to 97% |

**The goal is 95%, so it isn't there yet.** It also flagged 17 of 100 similar household
products that weren't recalled. We wrote the test items ourselves, so real lists may do
worse, and one rule was removed after it lowered these scores. The [accuracy
page](https://shelfrecall.vercel.app/accuracy) has the summary, and the [full
results](eval/results.md) include the ideas that failed.

## How it works

```mermaid
flowchart LR
    agencies["CPSC, FDA,<br>USDA, NHTSA"] --> job["Daily job<br>(GitHub Actions)"]
    job -->|"load recalls,<br>check saved lists"| db[("Postgres<br>(Neon)")]
    job -->|"new matches"| mail["Email<br>(Gmail)"]
    person(["Person"]) --> web["Website<br>(Next.js, Vercel)"]
    web --> api["Matching API<br>(FastAPI, Render)"]
    api --> db
    web -->|"sign-in links"| mail
```

1. **Load.** Each agency publishes in a different format. The daily job turns them all into
   one shape. If one agency is down, the others still update.
2. **Match.** A shared model number or barcode gives "Likely match". The same brand and a
   similar description gives "Check this". Rare words count more than common ones, and every
   match says why it was made.
3. **Watch.** New matches and their alerts are saved together, so a crash can't lose one. A
   second check, outside GitHub, sends a warning if the data gets old.

## Decisions worth reading

- [A language model didn't earn its place](docs/decisions/0010-fix-causes-not-meaning.md).
  Within one brand it would have caught about 3 more items and wrongly flagged about 7.
- [Show recalls rather than hide them](docs/decisions/0011-show-rather-than-hide.md). A rule
  that more than halved the false flags also hid real recalls, so it was removed.
- [Sign-in without passwords](docs/decisions/0008-saved-lists.md), and what a leaked database
  would not reveal.
- [Alert emails](docs/decisions/0012-alert-emails.md): why a rare duplicate is better than a
  lost alert.

All twelve are in [docs/decisions](docs/decisions).

## Ground rules

- It never says a product is safe. The most it says is "no match found", with the date and
  the sources checked.
- Every match links to the official notice.
- A list isn't stored unless the person saves it. They can delete it, or their whole account,
  at any time.

## Not covered

Vehicles, tires, and FDA recalls that weren't announced to the public.

## Run it

You need Docker, Python 3.11 or newer, and Node.js 22.18 or newer. Follow
[docs/setup.md](docs/setup.md), or [docs/hosting.md](docs/hosting.md) to put it online.

| Folder | What is in it |
| --- | --- |
| [fetchers](fetchers) | Downloads recalls and loads them into Postgres |
| [api](api) | The matcher, the web API, saved lists and alerts |
| [web](web) | The website |
| [eval](eval) | The test items, the scoring script and the results |
| [db](db) | Database migrations |

Tests run on every push.

## License

The code is available under the [MIT License](LICENSE). Recall notices come from
the U.S. Consumer Product Safety Commission, the U.S. Food and Drug Administration,
the U.S. Department of Agriculture and the National Highway Traffic Safety
Administration.
