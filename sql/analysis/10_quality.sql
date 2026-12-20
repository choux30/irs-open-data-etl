-- Question: How many rows and missing values survived validation?
-- Method: Join the monthly audit totals to per-field null profiles.
-- Finding: December 2026, all regions. One invalid ruling month was quarantined. All 109 negative incomes were retained.
-- Caveat: Row counts repeat for every field. Never sum them across fields.
SELECT q.*,p.field_name,p.null_count,round(100.0*p.null_rate,3) AS missing_pct
FROM quality_summary q JOIN null_profile p ON q.extract_month=p.extract_month
WHERE q.extract_month='{month}' AND p.extract_month='{month}' ORDER BY p.null_count DESC,p.field_name;
