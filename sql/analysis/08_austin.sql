-- Question: Which legacy activities appear at Austin, Texas mailing addresses?
-- Method: Split three slots with UNION and count distinct EIN-code pairs.
-- Finding: December 2026, all regions. 957 distinct Austin EINs include code 205, the most frequent legacy entry.
-- Caveat: City spelling must match Austin. Codes became obsolete in 1995. Groups overlap.
WITH local_orgs AS (
 SELECT ein,activity FROM organizations WHERE extract_month='{month}' AND state='TX' AND city='AUSTIN'
), slots AS (
 SELECT ein,substr(activity,1,3) AS code FROM local_orgs UNION
 SELECT ein,substr(activity,4,3) FROM local_orgs UNION SELECT ein,substr(activity,7,3) FROM local_orgs
)
SELECT s.code,coalesce(a.label,'Unmapped') AS activity,count(*) AS organizations
FROM slots s LEFT JOIN activity_codes a ON s.code=a.code AND a.extract_month='{month}'
WHERE s.code<>'000' GROUP BY 1,2 ORDER BY 3 DESC,1;
