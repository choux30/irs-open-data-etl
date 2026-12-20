# Verification record

Local run on December 20, 2026, using Python 3.12 and DuckDB 1.4.4.

| Check | Observed result |
| --- | --- |
| Synthetic pipeline | October and November 2026 each produced 10 accepted rows from 12, one duplicate and one future ruling. The comparison found one appearance, disappearance, status change and current-month ruling. |
| Automated checks | 43 pytest cases passed locally. Ruff lint and formatting passed. See the [GitHub Actions history](https://github.com/choux30/irs-open-data-etl/actions/workflows/ci.yml) for remote runs. |
| Full release | Independent CSV pass counted 1,990,059 unique EINs. One row failed ruling validation. All 156,960 Texas rows matched the regional data across 28 fields. |
| Replay | Repeated the full local export. Parquet receipts and the report matched. Rebuilt from the archived inputs into separate databases. Both scopes produced identical HTML and CSV results after ordering the approximate median input. |
| HTML | Checked 390 and 1280 pixel browser widths and opened all ten query sections. No horizontal page overflow. Tables have their own scrolling areas. |
| Cloud plan | Both CloudFormation templates passed cfn-lint locally. Ten generated statements parsed in the Athena dialect. S3 upload and version cleanup logic exercised with mocks. |

The independent asset check sorted all nonmissing integer amounts in descending order, summed the first 15,346 and divided by the total. The resulting 84.3609187% agrees with query 03. The SQL keeps the denominator explicit so another reviewer can repeat the calculation.

## Repeat the checks

Run the CI commands from the project root in a fresh virtual environment.

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
python run.py demo
python run.py demo
```

For the live audit, use the generated folder and actual posting month. Open the local database in Python.

```python
import duckdb

with duckdb.connect("data/all/eo.duckdb", read_only=True) as db:
    print(db.sql("SELECT * FROM quality_summary ORDER BY extract_month"))
    print(db.sql("SELECT extract_month, reason, count(*) FROM rejects GROUP BY 1, 2"))
    print(
        db.sql("""
        SELECT extract_month, count(*) AS retained, count(DISTINCT ein) AS unique_ids
        FROM organizations GROUP BY 1 ORDER BY 1
    """)
    )
```

The cloud checks verify structure and syntax. They cannot verify AWS permissions, billing, physical scans or query results. See the deployment runbook for those checks.
