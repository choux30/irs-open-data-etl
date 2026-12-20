from datetime import date, timedelta

from src.extract import ROOT


def previous(month):
    return (date.fromisoformat(month + "-01") - timedelta(days=1)).isoformat()[:7]


def queries(month, athena=False):
    for path in sorted((ROOT / "sql/analysis").glob("*.sql")):
        sql = path.read_text().replace("{previous}", previous(month)).replace("{month}", month)
        if athena:
            # DuckDB orders the approximate aggregate to stabilize independent rebuilds.
            sql = sql.replace(
                "approx_quantile(asset_amount,0.5 ORDER BY ein)",
                "approx_percentile(asset_amount,0.5)",
            )
        yield path.stem, sql


def results(db, month):
    out = {}
    for key, sql in queries(month):
        cursor = db.execute(sql)
        columns = [c[0] for c in cursor.description]
        out[key] = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
    return out
