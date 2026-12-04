"""Check CI secret delivery using a real disposable PostgreSQL connection."""

import os

import psycopg


def main():
    password = os.environ["PGPASSWORD"]
    if len(password) < 16:
        raise ValueError("CI must receive the database password from Actions Secrets")
    with psycopg.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=os.getenv("PGPORT", "5432"),
        user=os.getenv("PGUSER", "postgres"),
        dbname=os.getenv("PGDATABASE", "postgres"),
        password=password,
    ) as connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)
    print("CI secret received and verified against PostgreSQL; value not logged")


if __name__ == "__main__":
    main()
