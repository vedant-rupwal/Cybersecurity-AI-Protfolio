"""Apply ordered, checksummed PostgreSQL migrations before the API starts."""

import hashlib
import os
from pathlib import Path

import psycopg


MIGRATIONS = Path(__file__).parent / "migrations"


def main() -> None:
    files = sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))
    if not files:
        raise RuntimeError("No database migrations found")
    with psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(741206)")
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())"
            )
            cursor.execute("SELECT name, sha256 FROM schema_migrations")
            applied = dict(cursor.fetchall())
            for path in files:
                sql = path.read_text(encoding="utf-8")
                digest = hashlib.sha256(sql.encode()).hexdigest()
                if path.name in applied:
                    if applied[path.name] != digest:
                        raise RuntimeError(f"Previously applied migration changed: {path.name}")
                    print(f"Already applied: {path.name}")
                    continue
                cursor.execute(sql)
                cursor.execute(
                    "INSERT INTO schema_migrations (name, sha256) VALUES (%s, %s)",
                    (path.name, digest),
                )
                print(f"Applied: {path.name}")


if __name__ == "__main__":
    main()
