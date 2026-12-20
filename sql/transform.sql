CREATE OR REPLACE TEMP TABLE ranked AS
WITH typed AS (
 SELECT source_file, source_row, ? AS extract_month,
    trim(ein) AS original_ein, lpad(trim(ein),9,'0') AS ein,
    nullif(trim(name),'') AS name, upper(nullif(trim(city),'')) AS city,
    upper(nullif(trim(state),'')) AS state, nullif(trim(zip),'') AS zip,
    subsection AS subsection_code, deductibility AS deductibility_code,
    foundation AS foundation_code, status, activity, filing_req_cd AS filing_requirement_code,
    pf_filing_req_cd AS pf_filing_requirement_code, asset_cd AS asset_code,
    income_cd AS income_code, ntee_cd AS ntee_code,
    nullif(ruling,'000000') AS ruling_raw,
    try_strptime(nullif(ruling,'000000'),'%Y%m')::DATE AS ruling_date,
    nullif(tax_period,'000000') AS period_raw,
    try_strptime(nullif(tax_period,'000000'),'%Y%m')::DATE AS tax_period,
    asset_amt, income_amt, revenue_amt,
    try_cast(asset_amt AS BIGINT) AS asset_amount,
    try_cast(income_amt AS BIGINT) AS income_amount,
    try_cast(revenue_amt AS BIGINT) AS revenue_amount
 FROM raw
), checked AS (
 SELECT *, CASE
    WHEN original_ein IS NULL OR NOT regexp_full_match(original_ein,'[0-9]{1,9}')
         OR ein='000000000' THEN 'invalid_ein'
    WHEN name IS NULL THEN 'missing_name'
    WHEN (state IS NULL AND source_file <> 'eo4.csv') OR state NOT IN (SELECT unnest(?))
         OR (source_file='eo_tx.csv' AND state<>'TX') THEN 'invalid_state'
    WHEN ruling_raw IS NOT NULL AND (ruling_date IS NULL OR length(ruling_raw)<>6
         OR ruling_date<DATE '1900-01-01') THEN 'invalid_ruling'
    WHEN ruling_date > cast(extract_month||'-01' AS DATE) THEN 'future_ruling'
    WHEN period_raw IS NOT NULL AND (tax_period IS NULL OR length(period_raw)<>6)
         THEN 'invalid_period'
    WHEN asset_amt IS NOT NULL AND (NOT regexp_full_match(asset_amt,'-?[0-9]+')
         OR asset_amount IS NULL OR asset_amount<0) THEN 'invalid_assets'
    WHEN income_amt IS NOT NULL AND (NOT regexp_full_match(income_amt,'-?[0-9]+')
         OR income_amount IS NULL) THEN 'invalid_income'
    WHEN revenue_amt IS NOT NULL AND (NOT regexp_full_match(revenue_amt,'-?[0-9]+')
         OR revenue_amount IS NULL) THEN 'invalid_revenue'
 END AS issue
 FROM typed
)
SELECT *, CASE WHEN issue IS NOT NULL THEN issue
    WHEN row_number() OVER (PARTITION BY ein, issue IS NULL
         ORDER BY tax_period DESC NULLS LAST, source_file, source_row)>1 THEN 'duplicate_ein'
    END AS reason
FROM checked;
