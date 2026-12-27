"""Check items from the command line.

Usage: python -m shelfrecall_api.check "graco stroller" "box of pencils"
       python -m shelfrecall_api.check < items.txt
"""

import os
import sys

import psycopg

from .matcher import check_item

LOCAL_DATABASE = "postgresql://shelfrecall:shelfrecall@127.0.0.1:5432/shelfrecall"


def main() -> None:
    items = sys.argv[1:] or [line.strip() for line in sys.stdin if line.strip()]
    with psycopg.connect(os.environ.get("DATABASE_URL") or LOCAL_DATABASE) as connection:
        for item in items:
            result = check_item(connection, item)
            print(f"\n{item}\n  {result.answer}")
            if result.note:
                print(f"  {result.note}")
            for match in result.matches:
                print(f"  - {match.recall_date} {match.title}")
                print(f"    {'; '.join(match.reasons)}")
                print(f"    {match.url}")


if __name__ == "__main__":
    main()
