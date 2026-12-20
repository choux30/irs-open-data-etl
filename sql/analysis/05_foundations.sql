-- Question: How do asset profiles vary by foundation category?
-- Method: Reference join and approximate median among rows with assets.
-- Finding: December 2026, all regions. 130,819 private foundations and 1,533,188 public charities were classified.
-- Caveat: Restricted to subsection 03. Approximate medians vary across engines.
WITH groups_by_code AS (
 SELECT CASE WHEN f.code IN ('02','03','04') THEN 'Private foundations'
             WHEN f.code IN ('10','11','12','13','14','15','16','17','18','21','22','23','24','25')
             THEN 'Public charities' ELSE 'Other or unresolved' END AS category,
        asset_amount, o.ein
 FROM organizations o LEFT JOIN foundation_codes f ON o.foundation_code=f.code AND f.extract_month='{month}'
 WHERE o.extract_month='{month}' AND o.subsection_code='03'
)
SELECT category,count(*) AS organizations,count(asset_amount) AS reporters,
       approx_quantile(asset_amount,0.5 ORDER BY ein) AS median_assets
FROM groups_by_code GROUP BY 1 ORDER BY 2 DESC,1;
