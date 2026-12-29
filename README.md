# ShelfRecall

Paste a list of items, or choose a spreadsheet, and find out whether any of them has
been recalled. The file is read in your browser and never uploaded.

You can also save a list. It is checked again every day, and you can get an email when
something new matches.

ShelfRecall is meant for places that handle donated or used goods, such as food
pantries, thrift stores and daycares. They have no purchase records, so a
manufacturer can't contact them about a recall.

**Try it:** https://shelfrecall.vercel.app. The first check can take about a minute
if nobody has used it recently.

**Status:** early. It checks lists against CPSC recalls for household goods, FDA's
public notices for food, medicine and cosmetics, and USDA notices for meat, poultry
and eggs, and NHTSA recalls for child car seats. FDA and USDA go back five years. All are
updated daily. Vehicles and tires are not covered, and FDA's public notices don't include
every FDA recall.

**Accuracy:** in our tests it found 74 of 100 recalled household products, 33 of 40
FDA products, 35 of 40 USDA products and 27 of 30 car seats, so it still misses more
than one in four household products. It also flags some similar products that were not recalled. We wrote the test lines
ourselves, so real lists may do worse. See the [accuracy
page](https://shelfrecall.vercel.app/accuracy) or the [full
results](eval/results.md).

## Ground rules

- We never say a product is safe. The most we say is "no match found", with the
  date and the sources checked.
- Every match links to the official notice.
- A list is not stored unless the person chooses to save it. They can delete it, or their
  whole account, at any time.

## Database

Requires Docker.

```bash
docker compose up -d --wait
```

This starts an empty Postgres on port 5432.

## Load recalls

Requires Python 3.11 or newer.

```bash
cd fetchers
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m shelfrecall_fetchers.migrate
python -m shelfrecall_fetchers.load
```

This downloads every CPSC recall since 1973, about 28 MB, all USDA
notices, about 13 MB, NHTSA's car seat recalls and FDA's public notices. FDA takes about six minutes, because
its site asks for 30 seconds between requests. Add `--source cpsc` to load only one. Running it again
updates what is already there. `migrate` applies any new files in
[db/migrations](db/migrations), so run both again after adding one.

## Check a list

```bash
cd api
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m shelfrecall_api.check "grako stroller" "wooden crib"
```

To run the web API, start `uvicorn shelfrecall_api.app:app --reload` and open
http://127.0.0.1:8000/docs. Lists sent to `/check` are not saved or logged.

Saved lists need a shared secret, so that only the website can sign people in. Start both
the API and the website with the same `SITE_KEY`, such as `SITE_KEY=local`. After loading
recalls, `python -m shelfrecall_api.recheck` checks every saved list again.

The rules are explained in
[docs/decisions](docs/decisions).

## Website

Requires Node.js 22.18 or newer. With the web API running:

```bash
cd web
npm install
npm run dev
```

Open http://localhost:3000. Set `API_URL` if the API is not on port 8000. In development,
sign-in links are printed in the terminal instead of emailed.

## Feed test

```bash
cd fetchers && source .venv/bin/activate
python -m shelfrecall_fetchers.feed_test --days 90
```

Results are in [docs/feed-test.md](docs/feed-test.md).

## Tests

Run `pytest` in `fetchers`, `api` and `eval`, and `npm test` in `web`. GitHub runs all of
them on every push. Hosting is described in [docs/hosting.md](docs/hosting.md).

## License

The code is available under the [MIT License](LICENSE). Recall notices come from
the U.S. Consumer Product Safety Commission, the U.S. Food and Drug Administration,
the U.S. Department of Agriculture and the National Highway Traffic Safety
Administration.
