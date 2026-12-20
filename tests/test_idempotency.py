import pytest

from src.extract import checksum, fixture
from src.load_local import export, load


def digest(db):
    return db.execute(
        "select count(*),sha256(string_agg(to_json(o),'' order by extract_month,ein)) from organizations o"
    ).fetchone()


def test_replay(populated, tmp_path):
    before = digest(populated)
    export(populated, tmp_path, "2026-11")
    receipt = checksum(tmp_path / "curated/2026-11.json")
    assert not load(populated, *fixture("2026-11"))
    export(populated, tmp_path, "2026-11")
    assert digest(populated) == before
    assert receipt == checksum(tmp_path / "curated/2026-11.json")
    assert populated.execute("select count(*) from load_history").fetchone() == (2,)


def test_sealed_month(populated, tmp_path):
    folder, meta = fixture("2026-11")
    path = tmp_path / "2026-11.csv"
    path.write_text((folder / path.name).read_text() + "\n")
    with pytest.raises(ValueError, match="checksum"):
        load(populated, tmp_path, meta)
    meta["sources"][0]["sha256"] = checksum(path)
    with pytest.raises(ValueError, match="sealed"):
        load(populated, tmp_path, meta)
