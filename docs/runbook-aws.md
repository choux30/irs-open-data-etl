# Optional AWS deployment

**Status on December 20, 2026**

Prepared for owner review. No resources, verified alarms, live queries or AWS teardown runs yet. Deployment requires separate approval. The local report is independent of this procedure.

## 1. Prepare offline

Use the default data directory and the month of a completed full load. The plan verifies the local source and export receipts, derives seven Glue table schemas from actual Parquet files and writes CloudFormation and Athena SQL. The [example stack](../evidence/2026-12/lake.json) is from the measured December build. No access keys belong in project files or chat.

```bash
source .venv/bin/activate
python -m pip install -r requirements-aws.txt
MONTH=2026-12
python -m src.load_aws "$MONTH"
PLAN="data/all/aws/$MONTH"
```

Review the generated policy, destination, table schemas and SQL. Optional local validation uses `cfn-lint aws/budgets.yaml "$PLAN/lake.json"`. Do not run any of the following cloud steps until the owner approves.

## 2. Account owner sets alerts first

Protect the root account with MFA. Use AWS CLI v2 and short-lived non-root sessions. Verify the intended account, active credits, expiration, price sheet and existing alerts. Record the date and findings in [cost.md](cost.md). The commands below assume an authorized deployment profile in us-east-1 and a separate operator profile. Configure the actual profile names locally.

```bash
export AWS_DEFAULT_REGION=us-east-1
export AWS_PROFILE=eo-deploy
aws sts get-caller-identity
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
read -r -p "Budget email address " ALERT_EMAIL
aws cloudformation deploy --stack-name eo-bmf-alerts --template-file aws/budgets.yaml \
  --parameter-overrides Email="$ALERT_EMAIL" --tags Project=eo-bmf
aws budgets describe-budgets --account-id "$ACCOUNT"
```

Use Bash for the commands. Check both budgets and all email subscribers in Billing. Verify the early-spend warning and actual spend alerts above $1, $5 and $10. Review the zero-spend preset for a new account. Confirm the inbox works. Stop if delivery or cost coverage is uncertain. Save dated, redacted evidence. Alerts do not enforce a hard cap.

## 3. Deploy only after budget verification and approval

Use a dedicated environment with no existing database named eo_bmf or workgroup named eo-bmf-limited. The stack creates a managed policy but attaches it to no identities. It grants access to this lake and workgroup. The deployment identity separately needs authorization to provision these resources, manage policies and perform cleanup.

```bash
aws cloudformation deploy --stack-name eo-bmf-lake --template-file "$PLAN/lake.json" \
  --capabilities CAPABILITY_IAM --tags Project=eo-bmf
aws cloudformation describe-stacks --stack-name eo-bmf-lake --query 'Stacks[0].Outputs'
BUCKET=$(aws cloudformation describe-stack-resource --stack-name eo-bmf-lake \
  --logical-resource-id Lake --query StackResourceDetail.PhysicalResourceId --output text)
aws athena get-work-group --work-group eo-bmf-limited
aws s3api get-bucket-versioning --bucket "$BUCKET"
aws s3api get-bucket-lifecycle-configuration --bucket "$BUCKET"
```

Check public access blocking, encryption, versioning, the 90-day raw Standard-IA rule for eligible objects and seven-day result expiration. Noncurrent result versions expire after one additional day and expired delete markers are cleaned up. The workgroup must enforce the 100,000,000 byte limit and the project's results prefix. Inspect the Glue database and all seven table locations. Have the account owner attach the stack's OperatorPolicy to a dedicated operator role with no broader data permissions. Use the matching profile.

## 4. Upload and query

```bash
export AWS_PROFILE=eo-operator
aws sts get-caller-identity
python -m src.load_aws "$MONTH" --upload-bucket "$BUCKET" --account "$ACCOUNT" --verified-budgets
```

The flag is an operator attestation. It does not check email delivery. The uploader checks account, workgroup and expected bucket owner, and uses conditional puts. A failed upload can leave partial files. Wait for every object to verify before querying. Rerun with the same local files after an interruption. Investigate any metadata conflict. Keep one writer per month.

Use only the limited workgroup. Start with query 01. Check the results and bytes scanned before submitting another statement.

```bash
QUERY_ID=$(aws athena start-query-execution --work-group eo-bmf-limited \
  --query-execution-context Database=eo_bmf \
  --query-string "file://$PLAN/01_geography.sql" --query QueryExecutionId --output text)
aws athena get-query-execution --query-execution-id "$QUERY_ID" \
  --query 'QueryExecution.{State:Status.State,Reason:Status.StateChangeReason,Bytes:Statistics.DataScannedInBytes}'
```

Repeat the status command until the state is terminal. Only after SUCCEEDED, inspect the result.

```bash
aws athena get-query-results --query-execution-id "$QUERY_ID" --max-items 10
```

Repeat individually for the remaining SQL files. Match counts and asset totals to local CSVs. Approximate medians can vary. The renderer translates the ordered DuckDB approx_quantile call to Athena approx_percentile. All statements filter the projected month. Projection uses yyyy-MM from January 2020 through NOW. Query 09 requires two consecutive months. Save redacted console evidence and actual scan bytes. Stop on discrepancies or unexplained charges.

## 5. Retire the lake

Stop queries, preserve the needed evidence, remove the operator policy attachment and switch back to the authorized deployment role. Run the preview first. The project tag, account number and bucket must match. The second command permanently removes versions and delete markers under raw, curated and results, then deletes the lake stack. It checks for unexpected prefixes on each page. Use only a dedicated project bucket. A failure can leave partial cleanup.

```bash
export AWS_PROFILE=eo-deploy
python -m aws.teardown "$ACCOUNT"
# Only after verifying the preview and approving permanent deletion
python -m aws.teardown "$ACCOUNT" --delete-bucket "$BUCKET"
```

Verify DELETE_COMPLETE and confirm the bucket, Glue tables, database, managed policy and workgroup are gone. Check subsequent billing. Keep the alerts through the final billing check. To retire the separate alert stack only after confirming no one relies on it, use the following.

```bash
aws cloudformation delete-stack --stack-name eo-bmf-alerts
aws cloudformation wait stack-delete-complete --stack-name eo-bmf-alerts
```

The cleanup logic was exercised with mocked object versions. A full AWS lifecycle test remains outstanding.
