# ShelfRecall

Paste a list of items and find out whether any of them has been recalled.

ShelfRecall is meant for places that handle donated or used goods, such as food
pantries, thrift stores and daycares. They have no purchase records, so a
manufacturer can't contact them about a recall.

**Status:** early. The website runs locally and checks lists against CPSC recalls.
It is not hosted yet, and accuracy has not been measured. Food, medicine,
vehicle and most car seat recalls are not covered.

## Ground rules

- We never say a product is safe. The most we say is "no match found", with the
  date and the sources checked.
- Every match links to the official notice.
- A list is not stored unless the person chooses to save it.

## Database

Requires Docker.

```bash
docker compose up -d --wait
docker compose exec -T db psql -U shelfrecall < db/tests/schema_test.sql
```

This starts Postgres on port 5432 and creates the tables in
[db/migrations](db/migrations). Migrations only run by themselves on a new
database. To add a later one to an existing database:

```bash
docker compose exec -T db psql -U shelfrecall < db/migrations/003_matching.sql
```

## Load recalls

With the database running and the Python setup below done:

```bash
cd fetchers
python -m shelfrecall_fetchers.load
```

This downloads every CPSC recall since 1973, about 28 MB. Running it again
updates what is already there. Run it again after adding a migration.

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
[docs/decisions/0002-matching-rules.md](docs/decisions/0002-matching-rules.md).

## Website

Requires Node.js 22.18 or newer. With the web API running:

```bash
cd web
npm install
npm run dev
```

Open http://localhost:3000. Set `API_URL` if the API is not on port 8000.

## Feed test

Requires Python 3.11 or newer.

```bash
cd fetchers
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m shelfrecall_fetchers.feed_test --days 90
```

Results are in [docs/feed-test.md](docs/feed-test.md).
