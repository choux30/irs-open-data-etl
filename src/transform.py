"""Stage as strings, then type and rank in DuckDB without Python row loops."""

import csv

from src.extract import ROOT

HEADER = [
    "EIN",
    "NAME",
    "ICO",
    "STREET",
    "CITY",
    "STATE",
    "ZIP",
    "GROUP",
    "SUBSECTION",
    "AFFILIATION",
    "CLASSIFICATION",
    "RULING",
    "DEDUCTIBILITY",
    "FOUNDATION",
    "ACTIVITY",
    "ORGANIZATION",
    "STATUS",
    "TAX_PERIOD",
    "ASSET_CD",
    "INCOME_CD",
    "FILING_REQ_CD",
    "PF_FILING_REQ_CD",
    "ACCT_PD",
    "ASSET_AMT",
    "INCOME_AMT",
    "REVENUE_AMT",
    "NTEE_CD",
    "SORT_NAME",
]
STATES = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
    "PR",
    "VI",
    "GU",
    "MP",
    "AE",
    "AS",
    "AP",
    "FM",
    "MH",
    "AA",
    "PW",
]
CODES = ("subsection", "foundation", "activity", "filing_requirement")
FIELDS = [
    "ein",
    "name",
    "city",
    "state",
    "zip",
    "subsection_code",
    "ruling_date",
    "deductibility_code",
    "foundation_code",
    "status",
    "tax_period",
    "asset_amount",
    "income_amount",
    "revenue_amount",
    "activity",
    "filing_requirement_code",
    "pf_filing_requirement_code",
    "asset_code",
    "income_code",
    "ntee_code",
    "source_file",
    "source_row",
    "extract_month",
]


def references(db, month):
    sql = (ROOT / "sql/code_tables.sql").read_text()
    for table in CODES:
        db.execute(sql.format(table=table), [str(ROOT / f"reference/{table}.csv")])
        if db.execute("select count(*)-count(distinct code) from lookup").fetchone()[0]:
            raise ValueError("Duplicate or missing reference code")
        db.execute(
            f"create table if not exists {table}_codes as select *, cast(NULL as varchar) as extract_month from lookup limit 0"
        )
        db.execute(f"insert into {table}_codes select *,? from lookup", [month])


def stage(db, folder, meta):
    for idx, src in enumerate(meta["sources"]):
        path = folder / src["filename"]
        with path.open(encoding="utf-8-sig", newline="") as f:
            if next(csv.reader(f), []) != HEADER:
                raise ValueError(
                    f"IRS layout changed in {path.name}. Expected 28 columns in documented order."
                )
        action = "INSERT INTO raw" if idx else "CREATE OR REPLACE TEMP TABLE raw AS"
        # Explicit quoting matters even if the first quoted comma occurs late in the file.
        db.execute(
            action
            + """
            SELECT ? AS source_file, ordinality AS source_row, * EXCLUDE(ordinality)
            FROM read_csv(?, header=true, delim=',', quote='"', escape='"',
                          all_varchar=true, strict_mode=true, parallel=false) WITH ORDINALITY
        """,
            [path.name, str(path)],
        )
    db.execute((ROOT / "sql/transform.sql").read_text(), [meta["posted"][:7], STATES])
