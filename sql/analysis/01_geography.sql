-- Question: Where are the filing addresses?
-- Method: Window share across the entire snapshot, including other areas.
-- Finding: December 2026, all regions. California leads with 205,182 retained records. Texas follows with 156,960.
-- Caveat: The filing address may differ from the area served. No population adjustment.
SELECT coalesce(state,'Unspecified') AS area, count(*) AS organizations,
       round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_pct
FROM organizations WHERE extract_month='{month}'
GROUP BY 1 ORDER BY 2 DESC,1;
