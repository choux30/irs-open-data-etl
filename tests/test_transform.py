import csv

import pytest

from src.extract import fixture, posting
from src.transform import stage


def test_decoding_and_deduplication(populated):
    assert populated.execute("""select ein,name,income_amount,asset_amount,tax_period::varchar,label
      from organizations join subsection_codes on subsection_code=code and organizations.extract_month=subsection_codes.extract_month
      where organizations.extract_month='2026-11' and ein='000010001'""").fetchone() == (
        "000010001",
        "Sample, Club 1",
        -33,
        100,
        "2025-12-01",
        "501(c)(3)",
    )
    assert populated.execute("select distinct reason from rejects order by 1").fetchall() == [
        ("duplicate_ein",),
        ("future_ruling",),
    ]
    assert (
        "Earlier record"
        in populated.execute(
            "select raw_json from rejects where reason='duplicate_ein'"
        ).fetchone()[0]
    )


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("EIN", "", "invalid_ein"),
        ("EIN", "000000000", "invalid_ein"),
        ("EIN", "1234567890", "invalid_ein"),
        ("EIN", "X123", "invalid_ein"),
        ("NAME", " ", "missing_name"),
        ("STATE", "XX", "invalid_state"),
        ("STATE", "", "invalid_state"),
        ("RULING", "189912", "invalid_ruling"),
        ("RULING", "190900", "invalid_ruling"),
        ("RULING", "202613", "invalid_ruling"),
        ("RULING", "202611", "future_ruling"),
        ("TAX_PERIOD", "201913", "invalid_period"),
        ("INCOME_AMT", "1.8", "invalid_income"),
        ("ASSET_AMT", "-1", "invalid_assets"),
        ("REVENUE_AMT", "1e3", "invalid_revenue"),
        ("REVENUE_AMT", "-123", None),
        ("RULING", "000000", None),
        ("RULING", "190001", None),
        ("ZIP", "bad", None),
        ("INCOME_AMT", "9223372036854775808", "invalid_income"),
    ],
)
def test_validation(db, tmp_path, field, value, reason):
    folder, meta = fixture("2026-10")
    name = meta["sources"][0]["filename"]
    with (folder / name).open() as f:
        row = next(csv.DictReader(f))
    row[field] = value
    with (tmp_path / name).open("w") as f:
        writer = csv.DictWriter(f, row.keys())
        writer.writeheader()
        writer.writerow(row)
    stage(db, tmp_path, meta)
    assert db.execute("select reason from ranked").fetchone()[0] == reason


def test_layout(db, tmp_path):
    _, meta = fixture("2026-10")
    (tmp_path / "2026-10.csv").write_text("EIN,NAME\n123,Test")
    with pytest.raises(ValueError, match="layout"):
        stage(db, tmp_path, meta)


def test_index():
    assert posting("Posting date: <b>12/08/2026</b> Record Count:&nbsp;1,980,059") == (
        "2026-12-08",
        1980059,
    )
    with pytest.raises(ValueError):
        posting("not an index")


def test_unknown_dates_and_missing_assets(db, tmp_path):
    folder, meta = fixture("2026-10")
    name = meta["sources"][0]["filename"]
    with (folder / name).open() as stream:
        row = next(csv.DictReader(stream))
    row.update(RULING="000000", ASSET_AMT="", INCOME_AMT="0")
    with (tmp_path / name).open("w") as stream:
        writer = csv.DictWriter(stream, row.keys())
        writer.writeheader()
        writer.writerow(row)
    stage(db, tmp_path, meta)
    assert db.execute(
        "select reason,ruling_date,asset_amount,income_amount from ranked"
    ).fetchone() == (None, None, None, 0)
