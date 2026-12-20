-- Question: How often are both income and revenue reported as zero?
-- Method: Conditional counts by decade, with only complete pairs in the denominator.
-- Finding: December 2026, all regions. 834,009 of 1,407,286 complete pairs are both zero.
-- Caveat: Two zeros cannot establish inactivity. Unknown ruling dates are grouped separately.
WITH pairs AS (
 SELECT year(ruling_date)-year(ruling_date)%10 AS decade, count(*) AS complete_pairs,
 count(CASE WHEN income_amount=0 AND revenue_amount=0 THEN 1 END) AS both_zero
 FROM organizations WHERE extract_month='{month}' AND income_amount IS NOT NULL AND revenue_amount IS NOT NULL
 GROUP BY 1
)
SELECT *,round(100.0*both_zero/complete_pairs,2) AS share_pct FROM pairs ORDER BY 1 NULLS LAST;
