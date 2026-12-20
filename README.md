Public disclosure data only, downloaded from irs.gov. No private taxpayer or individual return data, ever.

# IRS open-data ETL

Python and DuckDB turn the monthly IRS Exempt Organizations Business Master File into auditable Parquet snapshots and a static report with ten SQL analyses. The local build runs without an AWS account.

**[Live demo](https://eo-bmf-december-2026.dyedtarragon512.chatgpt.site/)** · [All-region HTML](evidence/2026-12/all/index.html) · [Texas report](evidence/2026-12/texas/index.html) · [Source receipts](docs/data-sources.md) · [AWS runbook](docs/runbook-aws.md)

Open either saved HTML file in a browser after downloading the repository. No server is required. The optional AWS infrastructure has been validated locally and remains undeployed.

## December 2026 findings

![Registry, asset share and leading filing addresses](docs/findings.svg)

- **1,990,058 organizations** passed validation across all four regional files. Of these, 1,664,429 (83.64%) carry subsection 03.
- **84.36% of reported assets** belong to the largest 15,346 of 1,534,511 organizations reporting an amount. The numerator is $9,820,076,664,003. The denominator is $11,640,552,066,088. The ranking excludes 455,547 missing amounts, includes zeros and rounds the top group up.
- **156,960 Texas filing addresses** place Texas second after California. In Austin, 957 records carry legacy activity code 205. This measures a historical classification among listed organizations in the city, not all professional associations operating in the metro area.

The [IRS EO BMF extract](https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf) was posted December 8 and accessed December 20, 2026. The index listed **1,980,059** records. The CSV files contained **1,990,059** distinct EINs, exactly 10,000 more. An independent CSV pass confirmed the counts and the asset calculation. The discrepancy is unexplained and appears in the report. One row had an invalid ruling month (190900). The pipeline retained 109 negative incomes and 657 unmapped subsection records.

## Run on a Mac

Use Python 3.11 or 3.12. The build was tested with 3.12. From the unzipped project folder, run this command if Make is installed.

```bash
make demo
```

The first setup installs the pinned DuckDB package. After setup the demo needs no internet. The command processes two synthetic months, writes ten CSVs and prints the report path. To use Terminal without Make, run the following.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py demo
open data/demo/report/2026-11/index.html
```

| Goal | Command with the virtual environment active |
| --- | --- |
| Download the current Texas file | `python run.py texas` |
| Download all four regions | `python run.py all` |
| Rebuild from a month already archived locally | `python run.py all --cached 2026-12` |
| Create a separate archive and database | `python run.py all --home data/recheck` |
| Generate an AWS plan locally after the full load | `python -m src.load_aws 2026-12` |
| Install test tools and verify | `python -m pip install -r requirements-dev.txt` then `python -m pytest -q` |

Use the actual posting month printed by the live run in place of 2026-12. The current IRS links change over time. The project includes saved aggregate reports, lineage and two test CSVs. It excludes large raw files, local databases and row-level Parquet. Allow several GB of free disk space for a full load and temporary work. The three scopes have separate databases and never double-count Texas. A second run on the same posting reuses the archived bytes after checking the index. Use a new home to investigate a silent upstream revision.

## Architecture

```mermaid
flowchart TD
    A[IRS public CSVs] --> B[Immutable raw files and checksums]
    B --> C[DuckDB validation and ranking]
    D[Reference CSVs] --> C
    C --> E[Rejects and load history]
    C --> F[Monthly organization snapshots]
    F --> G[Ten SQL queries]
    F --> H[Partitioned Parquet]
    G --> I[HTML and CSV results]
    B -. approved upload .-> J[Private S3 bucket]
    H -. approved upload .-> J
    J --> K[Glue catalog and Athena]
```

1. Raw bytes are archived with a receipt. Corrections belong in the transform so the original evidence survives.
2. A month is committed atomically. The natural key is EIN plus extract month. Replays skip sealed inputs. Later months append history.
3. Zstandard-compressed Parquet partitions let the query engine read selected columns and months. Only the partition path carries the month in S3.
4. SQL joins versioned reference data for subsections, foundation categories, activities and filing requirements. Unmapped values remain inspectable.
5. Each successful load records per-file counts, checksums, timestamps and versions. Invalid and displaced records retain their original fields and first reason. Failed transactions preserve the last good snapshot.

[Schema and quality gates](docs/schema.md) · [Query pack](sql/analysis) · [Validation evidence](docs/verification.md)

## Failure modes

| Condition | Detection and response |
| --- | --- |
| Header changes, invalid CSV or checksum mismatch | Stop before accepting the month. Inspect the archived input and version the parser. |
| Duplicate EIN | Prefer the latest valid tax period. Resolve ties by file and record position. Keep losing rows in rejects. |
| Count drift | Flag every discrepancy. Roll back if the full input differs by more than 1% from the published count or if volume moves over 10% from the prior load. |
| Missing values or invalid records spike | Roll back on a null-rate rise over five percentage points or a live reject rate over 1%. |
| No adjacent month | Return no comparison. The two synthetic months exercise appearances, disappearances and status changes. |
| Excessive Athena scan | The proposed workgroup cancels above 100 MB per query. Check partition filters and projected columns before retrying. |
| Credits expire | Review account-wide budgets, prices and the cost log. Retire the lake if needed. The local demo remains available. |

## Limits, cost and next work

A registry snapshot cannot establish sector growth, compliance or revocation. Some churches and self-declared exempt organizations are absent. Ruling dates describe recognition among organizations still listed. Financial amounts reflect different reporting periods. The filing code shows a requirement, not evidence of a filed return. A blank amount and a reported zero have different meanings.

This run used local compute only. No AWS bill or free-tier status was verified. The proposed cloud layer keeps transforms local and uses S3, Glue Data Catalog and Athena for storage and queries. The measured batch fits on a laptop, so a Spark job and a continuously running database would add infrastructure without resolving a current bottleneck. A scheduled Lambda refresh would need a separate memory and runtime benchmark.

CI runs lint, tests and the offline fixture build without AWS credentials. This keeps unreviewed changes away from paid resources. The [cost log](docs/cost.md) tracks the proposed AWS controls and their verification status. Future work could add a dated revocation join, scheduled refresh and dbt models after more real snapshots accumulate.
