# Data provenance

The only live input is the [IRS Exempt Organizations Business Master File Extract](https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf). Data posted December 8, 2026, accessed December 20, 2026 UTC. The IRS replaces files at the same addresses. Future downloads can produce different results.

[IRC 6103](https://www.irs.gov/irm/part13/irm_13-001-023) generally protects returns and return information from disclosure except where authorized. This project uses only IRS public organization extracts and invented test records. Never include individual taxpayer records, private case material, notices, credentials or internal systems. The report contains aggregates. Original public rows and rejected records stay in the local working data. The optional AWS upload includes original public CSVs and curated data in a private bucket.

## Independent reconciliation

| Public file | Input | Retained | Rejected |
| --- | ---: | ---: | ---: |
| [Northeast](https://www.irs.gov/pub/irs-soi/eo1.csv) | 281,984 | 281,984 | 0 |
| [Mid-Atlantic and Great Lakes](https://www.irs.gov/pub/irs-soi/eo2.csv) | 730,311 | 730,311 | 0 |
| [Gulf Coast and Pacific Coast](https://www.irs.gov/pub/irs-soi/eo3.csv) | 972,661 | 972,660 | 1 |
| [Other areas](https://www.irs.gov/pub/irs-soi/eo4.csv) | 5,103 | 5,103 | 0 |
| Combined | 1,990,059 | 1,990,058 | 1 |
| [Texas, separate check](https://www.irs.gov/pub/irs-soi/eo_tx.csv) | 156,960 | 156,960 | 0 |

The index showed **1,980,059**. Both a standard-library CSV pass and DuckDB counted **1,990,059** regional rows with distinct EINs. Each record had 28 fields. The difference is 10,000 rows, about 0.505% of the posted count. No explanation is established. The report flags this even though it passes the chosen tolerance. The invalid ruling value was 190900. The Texas file matched the set of Texas rows across the regional inputs in all 28 fields. It is never added to the regional totals.

See [regional history](../evidence/2026-12/all/history.csv) and [Texas history](../evidence/2026-12/texas/history.csv) for the exact URL, SHA-256, download time, counts and load version per file. Neighboring manifests include the index checksum and server modification timestamps. The index checksum can change with unrelated HTML edits. SHA-256 verifies local bytes against recorded receipts. It cannot prove that the agency published a correct total.

## Definitions

The four reference CSVs follow the [January 2026 IRS information sheet](https://www.irs.gov/pub/foia/ig/tege/eo-info.pdf). Subsection categories consolidate classifications. Foundation and filing labels are shortened. Legacy activity definitions come from the activity table, with codes padded to three digits. Original terms are historical. The IRS discontinued these codes in 1995. An Austin activity count is limited to city AUSTIN and state TX. Each EIN is counted once per code, even with repeated slots. It cannot describe today's entire metro area.

- Unmapped codes remain visible. The query pack never infers a new classification for them.
- For primary filing requirements, the separate 990-PF flag takes priority. Form 990 and 990-EZ cannot be separated using code 01. A requirement does not establish submission.
- The asset calculation uses reported values from different tax periods. A blank amount contributes neither a zero nor a rank. The largest group contains the ceiling of 1% of reporters, with ties resolved by EIN.
- State shares use the retained registry as their denominator. A per-resident rate would require a second population source and matching geographic boundaries. That is outside the IRS-only scope.
- This is an independent project. IRS publication of the source does not imply endorsement. No additional dataset-specific reuse terms were identified on the extract page.
