# Schema 1.0

Version 1.0 introduced the December 2026 model. Load history also stores pipeline 1.0.0. Increment the minor schema version for additive fields. Increment the major version for renamed fields, changed types or key semantics. Document the migration and replay each archived posting into a new data directory in chronological order before switching readers. Never edit the original data.

## DuckDB tables

| Table | Grain and fields |
| --- | --- |
| organizations | One retained row per (ein, extract_month), checked before commit. The same EIN can recur in later months. |
| subsection_codes, foundation_codes, activity_codes, filing_requirement_codes | One row per (code, extract_month), with label and source_note. Stored as text. |
| load_history | Primary key (extract_month, source_file), source_url, sha256, rows_raw, rows_curated, rows_rejected, downloaded_at, loaded_at, pipeline_version, schema_version, scope and posted date. Times use UTC. |
| rejects | extract_month, source_file, source_row, first failing reason and raw_json. Re-read the archived file for exact CSV bytes. |
| quality_summary | Counts for one month, published_count where applicable, duplicate_eins, future_rulings, zip_warnings, negative_incomes and unknown_subsections. Duplicate counts represent displaced valid rows. |
| null_profile | One row per month and field, with null_count and null_rate from 0 to 1. |

## Organization fields

| Field | DuckDB type | Meaning |
| --- | --- | --- |
| ein | VARCHAR | Trimmed and padded to nine digits. All-zero, missing, non-digit and overlong values fail. |
| name, city, state, zip | VARCHAR | Trimmed, uppercase city and state, ZIP as supplied after trimming. Missing state is allowed only for region 4. ZIP warnings accept five or nine digits with an optional separating hyphen. |
| subsection_code, deductibility_code, foundation_code, status | VARCHAR | Preserve leading zeros. No implicit legal conclusions. |
| ruling_date, tax_period | DATE | First of month represents YYYYMM. Blank and 000000 become NULL. The day is a placeholder. Rulings before 1900 or after the posting month fail. |
| asset_amount, income_amount, revenue_amount | BIGINT | Whole dollars. Blank stays NULL. Negative income and revenue are preserved. This project quarantines negative assets. |
| activity, filing_requirement_code, pf_filing_requirement_code, asset_code, income_code, ntee_code | VARCHAR | Activity uses three three-digit slots. Other codes retain source formatting. |
| source_file, source_row | VARCHAR, BIGINT | File and one-based data record number after the header. |
| extract_month | VARCHAR | YYYY-MM from the posting date. A Parquet partition key, omitted inside each file. |

## Load contract

Headers must match all 28 names in order. Each valid EIN keeps its latest valid tax period, then the lexically first filename and lowest record number. Invalid rows cannot win. The first failure is recorded per row. Every committed row balances against raw input or rejects. A failed batch rolls back all its tables. Its source archive remains available for diagnosis.

A full release must be within 1% of the published total. No Texas-specific total appears on the index, so the initial Texas run checks file integrity, schema and internal reconciliation. Later batches fail if raw volume moves over 10% versus the last loaded snapshot or if any null rate increases by more than five percentage points. More than 1% rejected fails a live load. Synthetic fixtures deliberately exceed only that rejection limit. All thresholds are project choices. A new posting with the same month but changed metadata requires a separate working directory.

Seven tables are exported for Athena. Detailed rejects and local operational history stay in DuckDB. Checksums cover each Parquet file. Replaying identical inputs leaves the database rows and timestamps unchanged and regenerates derived files. Publishing a refreshed partition to S3 uses conditional writes. A new month creates a new partition.
