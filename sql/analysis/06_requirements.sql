-- Question: How do filing requirements vary with reported assets?
-- Method: Decode primary and separate PF flags, then count size bands.
-- Finding: December 2026, all regions. 1,026,087 records carry the 990-N requirement in this grouping.
-- Caveat: Requirement codes do not prove filing. Code 01 combines 990 and 990-EZ.
WITH forms AS (
 SELECT CASE WHEN o.pf_filing_requirement_code='1' THEN '990-PF'
        ELSE coalesce(f.label,'Unmapped') END AS requirement, asset_amount
 FROM organizations o LEFT JOIN filing_requirement_codes f
 ON o.filing_requirement_code=f.code AND f.extract_month='{month}'
 WHERE o.extract_month='{month}'
)
SELECT requirement,count(*) AS organizations,
 count(CASE WHEN asset_amount IS NULL THEN 1 END) AS unknown_assets,
 count(CASE WHEN asset_amount<100000 THEN 1 END) AS under_100k,
 count(CASE WHEN asset_amount>=100000 THEN 1 END) AS at_least_100k
FROM forms GROUP BY 1 ORDER BY 2 DESC,1;
