-- Question: What share of reported assets belongs to the largest 1%?
-- Method: Rank non-null amounts with an EIN tie break. Round group size up.
-- Finding: December 2026, all regions. 15,346 of 1,534,511 reporters account for 84.36% of recorded assets.
-- Caveat: Includes reported zeros. Reporting periods differ. Missing amounts are excluded.
WITH ranked AS (
 SELECT asset_amount, row_number() OVER (ORDER BY asset_amount DESC,ein) AS pos,
        count(*) OVER () AS n FROM organizations
 WHERE extract_month='{month}' AND asset_amount IS NOT NULL
), totals AS (
 SELECT count(*) AS reporters, count(CASE WHEN pos<=ceil(n/100.0) THEN 1 END) AS top_count,
        sum(CASE WHEN pos<=ceil(n/100.0) THEN asset_amount ELSE 0 END) AS top_assets,
        sum(asset_amount) AS total_assets FROM ranked
)
SELECT *, round(100.0*cast(top_assets AS double)/nullif(total_assets,0),2) AS share_pct FROM totals;
