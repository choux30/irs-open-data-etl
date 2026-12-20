"""Local plan by default. Explicit upload only, no credential files."""

import argparse
import base64
import json
import re

from aws.stack import template
from src.analysis import previous, queries
from src.extract import ROOT, checksum, verify
from src.load_local import TABLES, connect


def plan(home, month):
    previous(month)
    raw = home / "raw" / "eo_bmf" / f"dt={month}"
    meta = verify(raw, "all")
    if meta["posted"][:7] != month:
        raise ValueError("Unexpected source month")
    expected = json.loads((home / "curated" / f"{month}.json").read_text())
    files = {
        f"raw/eo_bmf/dt={month}/" + s["filename"]: raw / s["filename"] for s in meta["sources"]
    }
    files[f"raw/eo_bmf/dt={month}/manifest.json"] = raw / "manifest.json"
    parts = {t: home / "curated" / t / f"extract_month={month}" / "part.parquet" for t in TABLES}
    with connect(home) as db:
        lineage = db.execute(
            "select source_file,sha256 from load_history where extract_month=?", [month]
        ).fetchall()
        if dict(lineage) != {s["filename"]: s["sha256"] for s in meta["sources"]}:
            raise ValueError("Inconsistent load history")
    for t, path in parts.items():
        if checksum(path) != expected[t]:
            raise ValueError("Parquet receipt mismatch")
        files[path.relative_to(home).as_posix()] = path
    out = home / "aws" / month
    out.mkdir(parents=True, exist_ok=True)
    (out / "lake.json").write_text(json.dumps(template(parts), indent=2) + "\n")
    for key, sql in queries(month, athena=True):
        (out / (key + ".sql")).write_text(sql)
    print("Local plan:", out)
    return files


def upload(s3, bucket, account, files):
    for key, path in files.items():
        digest = checksum(path)
        target = {"Bucket": bucket, "Key": key, "ExpectedBucketOwner": account}
        try:
            with path.open("rb") as stream:
                s3.put_object(
                    **target,
                    Body=stream,
                    IfNoneMatch="*",
                    ServerSideEncryption="AES256",
                    ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode(),
                    Metadata={"sha256": digest},
                )
        except s3.exceptions.ClientError as err:
            if err.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
                raise
            if s3.head_object(**target)["Metadata"].get("sha256") != digest:
                raise ValueError("Existing key differs. Stop and investigate " + key) from err
        print("Verified", key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("month")
    parser.add_argument("--upload-bucket")
    parser.add_argument("--account")
    parser.add_argument("--verified-budgets", action="store_true")
    args = parser.parse_args()
    files = plan(ROOT / "data" / "all", args.month)
    if not args.upload_bucket:
        return
    if not (args.verified_budgets and re.fullmatch(r"[0-9]{12}", args.account or "")):
        parser.error("Upload requires the expected account number and confirmed budget alerts")
    import boto3

    who = boto3.client("sts").get_caller_identity()
    if who["Account"] != args.account or who["Arn"].endswith(":root"):
        raise ValueError("Unexpected account or root session")
    cfg = boto3.client("athena").get_work_group(WorkGroup="eo-bmf-limited")["WorkGroup"][
        "Configuration"
    ]
    if (
        not cfg["EnforceWorkGroupConfiguration"]
        or cfg["BytesScannedCutoffPerQuery"] > 100000000
        or cfg["ResultConfiguration"]["OutputLocation"] != f"s3://{args.upload_bucket}/results/"
    ):
        raise ValueError("Workgroup limit or destination mismatch")
    upload(boto3.client("s3"), args.upload_bucket, args.account, files)


if __name__ == "__main__":
    main()
