import duckdb

from report.build_report import render
from src.analysis import queries, results
from src.load_local import TABLES, export


def test_all_queries(populated):
    a, b, c, d, e, f, g, h, i, j = results(populated, "2026-11").values()
    assert a == [{"area": "TX", "organizations": 10, "share_pct": 100}]
    assert b[-1]["cumulative"] == 10 and b[-1]["organizations"] == 1
    assert c[0]["total_assets"] == 5600 and c[0]["share_pct"] == 19.64
    assert d[0]["other"] == 1 and d[0]["c3"] == 6
    assert e[0]["organizations"] == 5
    assert f[0]["organizations"] == 9 and f[0]["requirement"] == "990-N"
    assert sum(row["both_zero"] for row in g) == 9
    assert h == [{"code": "205", "activity": "Professional association", "organizations": 5}]
    assert i == [{"appeared": 1, "disappeared": 1, "status_changes": 1, "rulings_this_month": 1}]
    assert [
        j[0][k]
        for k in [
            "duplicate_eins",
            "zip_warnings",
            "negative_incomes",
            "future_rulings",
            "unknown_subsections",
        ]
    ] == [1] * 5
    assert results(populated, "2026-10")["09_changes"] == []


def test_parquet_parity(populated, tmp_path):
    with duckdb.connect() as mirror:
        for m in ["2026-10", "2026-11"]:
            export(populated, tmp_path, m)
        for table in TABLES:
            path = str(tmp_path / f"curated/{table}/*/*.parquet").replace("'", "''")
            mirror.execute(
                f"CREATE VIEW {table} AS FROM read_parquet('{path}',hive_partitioning=true)"
            )
        assert results(mirror, "2026-11") == results(populated, "2026-11")


def test_report(populated, tmp_path):
    text = render(populated, tmp_path, "2026-11", "demo").read_text()
    assert "Synthetic demo" in text and text.count("View SQL") == 10
    assert "Sample, Club" not in text
    assert len(list(tmp_path.rglob("*.csv"))) == 10
    sql = list(queries("2026-11", athena=True))
    assert "approx_percentile(" in sql[4][1]
    assert all("2026-11" in s and "{month}" not in s for _, s in sql)
