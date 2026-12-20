"""A failed gate rolls back the whole month. Warnings remain queryable."""

from src.transform import FIELDS


class QualityError(ValueError):
    pass


def check_counts(raw, accepted, rejected, published=None, previous=None, live=True):
    if not accepted or accepted + rejected != raw:
        raise QualityError("Empty or unreconciled load")
    if published is not None and abs(raw - published) > published * 0.01:
        raise QualityError("Outside 1% of published count")
    if previous and abs(raw - previous) > previous * 0.1:
        raise QualityError("Volume changed by more than 10%")
    if live and rejected > raw * 0.01:
        raise QualityError("More than 1% rejected")


def check_nulls(current, prior):
    for col, rate in current.items():
        if col in prior and rate - prior[col] > 0.050000001:
            raise QualityError(f"Null rate jumped by over five percentage points: {col}")


def audit(db, month, meta):
    prior = db.execute(
        "select max(extract_month) from load_history where extract_month<?", [month]
    ).fetchone()[0]
    previous = db.execute(
        "select sum(rows_raw) from load_history where extract_month=?", [prior]
    ).fetchone()[0]
    raw = db.execute("select count(*) from raw").fetchone()[0]
    rejects = db.execute("select count(*) from rejects where extract_month=?", [month]).fetchone()[
        0
    ]
    n, unique, invalid, zip_errors, negative, unknown = db.execute(
        """
        SELECT count(*), count(distinct ein),
        countif(ein is null or not regexp_full_match(ein,'[0-9]{9}')),
        countif(zip IS NULL OR NOT regexp_full_match(zip,'[0-9]{5}(-?[0-9]{4})?')),
        countif(income_amount<0), countif(c.code is null)
        FROM organizations o LEFT JOIN subsection_codes c ON o.subsection_code=c.code AND o.extract_month=c.extract_month
        WHERE o.extract_month=?""",
        [month],
    ).fetchone()
    if n != unique or invalid:
        raise QualityError("EIN key invariant failed")
    published = meta["published"] if meta["scope"] == "all" else None
    check_counts(raw, n, rejects, published, previous, meta["scope"] != "demo")
    columns = ", ".join(f"count(*)-count({col})" for col in FIELDS)
    counts = db.execute(
        f"select {columns} from organizations where extract_month=?", [month]
    ).fetchone()
    rates = {col: v / n for col, v in zip(FIELDS, counts, strict=True)}
    baseline = dict(
        db.execute(
            "select field_name,null_rate from null_profile where extract_month=?",
            [prior],
        ).fetchall()
    )
    check_nulls(rates, baseline)
    db.executemany(
        "insert into null_profile values (?,?,?,?)",
        [(month, k, v, rates[k]) for k, v in zip(FIELDS, counts, strict=True)],
    )
    duplicates, future = db.execute(
        """select coalesce(countif(reason='duplicate_ein'),0),coalesce(countif(reason='future_ruling'),0)
        from rejects where extract_month=?""",
        [month],
    ).fetchone()
    if published and published != raw:
        print(f"WARNING: observed {raw:,} vs IRS {published:,} ({raw - published:+,}).")
    db.execute(
        "insert into quality_summary values (?,?,?,?,?,?,?,?,?,?)",
        [
            month,
            raw,
            n,
            rejects,
            published,
            duplicates,
            future,
            zip_errors,
            negative,
            unknown,
        ],
    )
