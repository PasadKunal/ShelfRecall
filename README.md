# ShelfRecall

Paste a list of items and find out whether any of them has been recalled.

ShelfRecall is meant for places that handle donated or used goods, such as food
pantries, thrift stores and daycares. They have no purchase records, so a
manufacturer can't contact them about a recall.

**Try it:** https://shelfrecall.vercel.app. The first check can take about a minute
if nobody has used it recently.

**Status:** early. It checks lists against CPSC recalls for household goods, and
USDA notices for meat, poultry and eggs from the last five years. Both are updated
daily. Other food, medicine, vehicle and most car seat recalls are not covered.

**Accuracy:** it found 76 of 100 recalled household products in our test, so it
still misses about one in four. It flagged 19 of 100 similar products that were
not recalled, and none of 144 unrelated items. For meat, poultry and eggs it found
31 of 40. We wrote the test lines ourselves, so real lists may do worse. See the
[accuracy page](https://shelfrecall.vercel.app/accuracy) or [the full
results](eval/results.md).

## Ground rules

- We never say a product is safe. The most we say is "no match found", with the
  date and the sources checked.
- Every match links to the official notice.
- A list is not stored unless the person chooses to save it.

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

This downloads every CPSC recall since 1973, about 28 MB, and all USDA notices, about
13 MB. Add `--source fsis` to load only one of them. Running it again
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
http://127.0.0.1:8000/docs. Lists sent to it are not saved or logged.

The rules are explained in
[docs/decisions](docs/decisions).

## Website

Requires Node.js 22.18 or newer. With the web API running:

```bash
cd web
npm install
npm run dev
```

Open http://localhost:3000. Set `API_URL` if the API is not on port 8000.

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
the U.S. Consumer Product Safety Commission and the U.S. Department of Agriculture.
