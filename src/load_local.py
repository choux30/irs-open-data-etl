"""One transaction per snapshot. Parquet is a rebuildable derivative."""

import json
import os
import tempfile
from pathlib import Path

import duckdb

from src.extract import ROOT, checksum
from src.quality import audit
from src.transform import CODES, FIELDS, references, stage

VERSION = "1.0.0"
SCHEMA = "1.0"
PARTITIONED = ("organizations", "quality_summary", "null_profile")
TABLES = PARTITIONED + tuple(c + "_codes" for c in CODES)


def connect(home):
    home.mkdir(exist_ok=True, parents=True)
    db = duckdb.connect(str(home / "eo.duckdb"))
    db.execute("SET threads=3; SET memory_limit='3GB'; SET TimeZone='UTC'")
    db.execute((ROOT / "sql/schema.sql").read_text())
    return db


def load(db, folder, meta):
    month = meta["posted"][:7]
    sources = meta["sources"]
    identity = sorted((s["filename"], s["sha256"], meta["scope"], VERSION, SCHEMA) for s in sources)
    for s in sources:
        if checksum(folder / s["filename"]) != s["sha256"]:
            raise ValueError("Source checksum mismatch")
    existing = db.execute(
        """select source_file,sha256,scope,pipeline_version,schema_version
        from load_history where extract_month=? order by source_file""",
        [month],
    ).fetchall()
    if existing:
        if identity != existing:
            raise ValueError(
                "Month already sealed with different inputs or version. Use a fresh --home."
            )
        return False
    if db.execute(
        "select count(*) from load_history where scope<>? or extract_month>?",
        [meta["scope"], month],
    ).fetchone()[0]:
        raise ValueError("Use the same scope and load in chronological order")
    db.execute("BEGIN")
    try:
        references(db, month)
        stage(db, folder, meta)
        db.execute(
            "CREATE TABLE IF NOT EXISTS organizations AS SELECT "
            + ",".join(FIELDS)
            + " FROM ranked LIMIT 0"
        )
        db.execute(
            "INSERT INTO organizations SELECT "
            + ",".join(FIELDS)
            + " FROM ranked WHERE reason IS NULL"
        )
        db.execute("""INSERT INTO rejects SELECT r.extract_month,r.source_file,r.source_row,r.reason,to_json(b)
            FROM ranked r JOIN raw b USING(source_file,source_row) WHERE reason IS NOT NULL""")
        audit(db, month, meta)
        for s in sources:
            counts = db.execute(
                """select count(*),countif(reason is null),countif(reason is not null)
                from ranked where source_file=?""",
                [s["filename"]],
            ).fetchone()
            if not counts[0]:
                raise ValueError("Empty input file")
            db.execute(
                "insert into load_history values (?,?,?,?,?,?,?,?,now(),?,?,?,?)",
                [
                    month,
                    s["filename"],
                    s["url"],
                    s["sha256"],
                    *counts,
                    s["downloaded"],
                    VERSION,
                    SCHEMA,
                    meta["scope"],
                    meta["posted"],
                ],
            )
        db.execute("DROP TABLE ranked; DROP TABLE raw; COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise
    return True


def export(db, home, month):
    """Write each file atomically. A receipt seals the complete export for upload."""
    # Stable Parquet row groups and reproducible approximate aggregates on replay.
    db.execute("SET threads=1")
    manifest = {}
    for table in TABLES:
        path = home / "curated" / table / f"extract_month={month}" / "part.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        key = "field_name" if table == "null_profile" else "1"
        sql = f"SELECT * EXCLUDE(extract_month) FROM {table} WHERE extract_month='{month}' ORDER BY {key}"
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            part = Path(tmp) / "part.parquet"
            db.execute(f"COPY ({sql}) TO ? (FORMAT parquet, COMPRESSION zstd)", [str(part)])
            os.replace(part, path)
        manifest[table] = checksum(path)
    receipt = home / "curated" / f"{month}.json"
    receipt.write_text(json.dumps(manifest, indent=2) + "\n")
