-- Bind the CSV path, do not let type inference remove leading zeroes.
CREATE OR REPLACE TEMP TABLE lookup AS
SELECT code, label, 'IRS EO BMF information sheet, Jan 2026 / {table}' AS source_note
FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='"', escape='"');
