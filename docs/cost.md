# Cost and deployment record

| Review date | Stage | Evidence | Actual AWS charge |
| --- | --- | --- | --- |
| 2026-12-20 | Local only | Python, DuckDB, cached replay and offline cloud template validation | No AWS calls or resources from this build. Account bill unverified. |

Account plan, credits, expiry, alert delivery, actual Athena scans and teardown remain unverified. Do not claim a monthly AWS price from these tests. The first full local export plus four public CSVs used about 413 MB before manifests, request overhead and any query results. Each retained monthly posting adds storage.

Before deployment record the region, [account plan and credits](https://aws.amazon.com/free/), expiry date, [S3 rates](https://aws.amazon.com/s3/pricing/), [Athena rates](https://aws.amazon.com/athena/pricing/), [Glue prices](https://aws.amazon.com/glue/pricing/) and [Budgets terms](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/). Include minimum billable reads, request charges, versions, transitions, minimum storage durations, retrieval and data transfer. Recheck after credits expire. No fixed-dollar estimate is a cap.

The budget template uses actual monthly cost thresholds above $1, $5 and $10 plus an early warning above 0.1% of $1 ($0.001). These apply to the whole account. Verify the AWS zero-spend preset as well on a new account. [Budget alerts](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) can lag usage. They do not disable services. The [Athena workgroup](https://docs.aws.amazon.com/athena/latest/ug/workgroups-setting-control-limits-cloudwatch.html) cancels a query crossing 100,000,000 scanned bytes. Bytes already scanned can incur charges. The limit is per query and does not limit the total number of queries.

After approval, add a dated row for every billing month with actual spend by service, scan bytes, credits, alert confirmation and any teardown date. Keep originals private and remove identifiers from evidence before sharing.
