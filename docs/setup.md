# Run it on your computer

Start with the database, load the recalls, then run the API and the website. Each block of
commands starts from the root of the repo.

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

This downloads every CPSC recall since 1973 (about 28 MB), USDA's notices (about 13 MB),
NHTSA's car seat recalls and FDA's public notices. FDA takes about six minutes, because its
site asks for 30 seconds between requests. Add `--source cpsc` to load only one agency.

Running it again updates what is already there. `migrate` applies any new files in
[db/migrations](../db/migrations), so run both again after adding one.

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
recalls, `python -m shelfrecall_api.recheck` checks every saved list again, and
`python -m shelfrecall_api.alerts` emails the new matches if a mailbox is set up.

The rules are explained in [decisions](decisions).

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

Results are in [feed-test.md](feed-test.md).

## Tests

Run `pytest` in `fetchers`, `api` and `eval`, and `npm test` in `web`. GitHub runs all of
them on every push. Hosting is described in [hosting.md](hosting.md).
