CREATE TABLE IF NOT EXISTS load_history (
 extract_month VARCHAR, source_file VARCHAR, source_url VARCHAR, sha256 VARCHAR,
 rows_raw BIGINT, rows_curated BIGINT, rows_rejected BIGINT,
 downloaded_at TIMESTAMPTZ, loaded_at TIMESTAMPTZ, pipeline_version VARCHAR,
 schema_version VARCHAR, scope VARCHAR, posted DATE,
 PRIMARY KEY(extract_month,source_file)
);
CREATE TABLE IF NOT EXISTS rejects (
 extract_month VARCHAR, source_file VARCHAR, source_row BIGINT, reason VARCHAR, raw_json VARCHAR
);
CREATE TABLE IF NOT EXISTS null_profile (
 extract_month VARCHAR, field_name VARCHAR, null_count BIGINT, null_rate DOUBLE
);
CREATE TABLE IF NOT EXISTS quality_summary (
 extract_month VARCHAR PRIMARY KEY, rows_raw BIGINT, rows_curated BIGINT, rows_rejected BIGINT,
 published_count BIGINT, duplicate_eins BIGINT, future_rulings BIGINT, zip_warnings BIGINT,
 negative_incomes BIGINT, unknown_subsections BIGINT
);
