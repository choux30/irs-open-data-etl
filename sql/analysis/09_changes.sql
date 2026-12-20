-- Question: What changed since the previous calendar month?
-- Method: Partition filters, full outer join and a guard against missing snapshots.
-- Finding: December 2026, all regions. Only one real snapshot is present. The two-month fixture has one change of each kind.
-- Caveat: An appearance or disappearance does not establish a ruling or revocation.
WITH before_data AS (
 SELECT ein,status FROM organizations WHERE extract_month='{previous}'
), after_data AS (
 SELECT ein,status,ruling_date FROM organizations WHERE extract_month='{month}'
)
SELECT count(CASE WHEN b.ein IS NULL THEN 1 END) AS appeared,
 count(CASE WHEN a.ein IS NULL THEN 1 END) AS disappeared,
 count(CASE WHEN b.ein IS NOT NULL AND a.ein IS NOT NULL AND b.status IS DISTINCT FROM a.status THEN 1 END) AS status_changes,
 count(CASE WHEN a.ruling_date=DATE '{month}-01' THEN 1 END) AS rulings_this_month
FROM before_data b FULL OUTER JOIN after_data a ON b.ein=a.ein
HAVING count(b.ein)>0 AND count(a.ein)>0;
