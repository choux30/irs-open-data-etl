import pytest

from src.extract import checksum, fixture
from src.load_local import load
from src.quality import QualityError, check_counts, check_nulls


@pytest.mark.parametrize(
    "counts",
    [(0, 0, 0), (10, 9, 0), (100, 100, 0, 120), (100, 98, 2), (100, 100, 0, None, 150)],
)
def test_fatal_gates(counts):
    with pytest.raises(QualityError):
        check_counts(*counts)


def test_warning_band():
    check_counts(1990059, 1990058, 1, 1980059)
    check_nulls({"zip": 0.05}, {"zip": 0})
    with pytest.raises(QualityError):
        check_nulls({"zip": 0.051}, {"zip": 0})


def test_rollback(db, tmp_path):
    load(db, *fixture("2026-10"))
    folder, meta = fixture("2026-11")
    path = tmp_path / "2026-11.csv"
    path.write_text((folder / path.name).read_text().replace("78701", ""))
    meta["sources"][0]["sha256"] = checksum(path)
    with pytest.raises(QualityError, match="Null rate"):
        load(db, tmp_path, meta)
    for table in (
        "load_history",
        "organizations",
        "rejects",
        "activity_codes",
        "quality_summary",
    ):
        assert db.execute(f"select distinct extract_month from {table}").fetchall() == [
            ("2026-10",)
        ]
    assert load(db, *fixture("2026-11"))
