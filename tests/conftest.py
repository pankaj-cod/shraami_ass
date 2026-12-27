"""Tests use their own databases (repair_test), so they never touch the demo data."""
import os

import psycopg
import pytest

DEMO_DSN = os.getenv("PG_DSN", "postgresql://repair:repair@127.0.0.1:5433/repair")
os.environ["PG_DSN"] = DEMO_DSN.rsplit("/", 1)[0] + "/repair_test"
os.environ["MONGO_DB"] = "repair_test"
os.environ["LANGSMITH_TRACING"] = "false"


@pytest.fixture(scope="session")
def test_database():
    with psycopg.connect(DEMO_DSN, autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname = 'repair_test'").fetchone():
            db.execute("CREATE DATABASE repair_test")


@pytest.fixture
def fresh(test_database):
    from voice_agent import mongo, postgres
    postgres.reset()
    mongo.reset()
