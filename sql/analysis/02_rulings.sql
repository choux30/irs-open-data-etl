-- Question: Which ruling decades appear in this snapshot?
-- Method: Group known dates by decade, then compute a running sum.
-- Finding: December 2026, all regions. 595,947 records have ruling dates in the partial 2020s.
-- Caveat: Only organizations still listed are visible. The latest decade is incomplete.
WITH cohorts AS (
 SELECT year(ruling_date)-year(ruling_date)%10 AS decade, count(*) AS organizations
 FROM organizations WHERE extract_month='{month}' AND ruling_date IS NOT NULL
 GROUP BY 1
)
SELECT decade,organizations,sum(organizations) OVER (ORDER BY decade) AS cumulative
FROM cohorts ORDER BY 1;
