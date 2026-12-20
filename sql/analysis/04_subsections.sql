-- Question: How much of each area's registry falls into four common subsections?
-- Method: Reference join, conditional aggregation and a residual group.
-- Finding: December 2026, all regions. 1,664,429 records carry subsection 03, including 135,318 in Texas.
-- Caveat: Other includes unknown codes. Subsection is not a determination of deductibility.
SELECT coalesce(state,'Unspecified') AS area,
 count(CASE WHEN c.code='03' THEN 1 END) AS c3,
 count(CASE WHEN c.code='04' THEN 1 END) AS c4,
 count(CASE WHEN c.code='06' THEN 1 END) AS c6,
 count(CASE WHEN c.code='07' THEN 1 END) AS c7,
 count(CASE WHEN c.code IS NULL OR c.code NOT IN ('03','04','06','07') THEN 1 END) AS other
FROM organizations o LEFT JOIN subsection_codes c ON c.code=o.subsection_code AND c.extract_month='{month}'
WHERE o.extract_month='{month}' GROUP BY 1 ORDER BY 2 DESC,1;
