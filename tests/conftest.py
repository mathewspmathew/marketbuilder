import os
import uuid

import pytest

from mb import store as store_mod

PG_URL = os.getenv("TEST_DATABASE_URL", "")  # e.g. postgresql://postgres:test@localhost:55432/postgres


@pytest.fixture(params=["sqlite", "postgres"])
def target(request, tmp_path):
    """A fresh, empty store location: a SQLite file, and (if TEST_DATABASE_URL is set) a new Postgres database."""
    if request.param == "sqlite":
        yield tmp_path / "t.sqlite"
        return
    if not PG_URL:
        pytest.skip("TEST_DATABASE_URL not set")
    import psycopg

    name = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name}")
    url = PG_URL.rsplit("/", 1)[0] + f"/{name}"
    yield url
    pool = store_mod._pools.pop(url, None)
    if pool:
        pool.close()
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE {name} WITH (FORCE)")
