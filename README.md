# ShelfRecall

Paste a list of items and find out whether any of them has been recalled.

ShelfRecall is meant for places that handle donated or used goods, such as food
pantries, thrift stores and daycares. They have no purchase records, so a
manufacturer can't contact them about a recall.

**Status:** early. The recall feeds are being tested before the matcher is built.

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
docker compose exec -T db psql -U shelfrecall < db/migrations/002_codes_on_recalls.sql
```

## Load recalls

With the database running and the Python setup below done:

```bash
cd fetchers
python -m shelfrecall_fetchers.load
```

This downloads every CPSC recall since 1973, about 28 MB. Running it again
updates what is already there.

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
