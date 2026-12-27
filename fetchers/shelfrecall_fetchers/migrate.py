"""Apply any database migrations that haven't run yet.

Usage: python -m shelfrecall_fetchers.migrate
"""

import os
from pathlib import Path

import psycopg

from .load import LOCAL_DATABASE

MIGRATIONS = Path(__file__).resolve().parents[2] / "db" / "migrations"


def apply_migrations(connection: psycopg.Connection, folder: Path) -> list[str]:
    """Run new files in name order and remember them. The caller commits."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            name       text PRIMARY KEY,
            applied_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    # Two runs at once would both try to create the same tables.
    connection.execute("LOCK TABLE schema_migrations IN EXCLUSIVE MODE")
    done = {name for (name,) in connection.execute("SELECT name FROM schema_migrations")}
    new = [file for file in sorted(folder.glob("*.sql")) if file.name not in done]
    for file in new:
        connection.execute(file.read_text(encoding="utf-8"))
        connection.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (file.name,))
    return [file.name for file in new]


def main() -> None:
    # `or` also covers a variable that is set but empty.
    url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE
    with psycopg.connect(url) as connection:
        applied = apply_migrations(connection, MIGRATIONS)
    print("Applied:", ", ".join(applied) or "nothing new")


if __name__ == "__main__":
    main()
