import pytest

from src.extract import fixture
from src.load_local import connect, load


@pytest.fixture
def db(tmp_path):
    with connect(tmp_path) as connection:
        yield connection


@pytest.fixture
def populated(db):
    for month in ("2026-10", "2026-11"):
        load(db, *fixture(month))
    return db
