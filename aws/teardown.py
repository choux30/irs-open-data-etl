"""Remove only the dedicated lake stack. Billing alerts remain until separately retired."""

import argparse
import re

STACK = "eo-bmf-lake"


def empty(s3, bucket, account):
    target = {"Bucket": bucket, "ExpectedBucketOwner": account}
    while True:
        page = s3.list_object_versions(**target, MaxKeys=1000)
        objects = [
            {"Key": obj["Key"], "VersionId": obj["VersionId"]}
            for kind in ("Versions", "DeleteMarkers")
            for obj in page.get(kind, [])
        ]
        if not objects:
            break
        if any(not obj["Key"].startswith(("raw/", "curated/", "results/")) for obj in objects):
            raise ValueError("Unexpected object in project bucket. Stop for review.")
        response = s3.delete_objects(**target, Delete={"Objects": objects})
        if response.get("Errors"):
            raise RuntimeError(response["Errors"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("account")
    parser.add_argument("--delete-bucket", help="Exact physical bucket from preview")
    args = parser.parse_args()
    import boto3

    caller = boto3.client("sts").get_caller_identity()
    if (
        not re.fullmatch(r"\d{12}", args.account)
        or caller["Account"] != args.account
        or caller["Arn"].endswith(":root")
    ):
        parser.error("Wrong AWS identity")
    cfn = boto3.client("cloudformation")
    stack = cfn.describe_stacks(StackName=STACK)["Stacks"][0]
    if {"Key": "Project", "Value": "eo-bmf"} not in stack.get("Tags", []):
        parser.error("Missing project tag")
    bucket = cfn.describe_stack_resource(StackName=stack["StackId"], LogicalResourceId="Lake")[
        "StackResourceDetail"
    ]["PhysicalResourceId"]
    print("Stack", stack["StackId"], "bucket", bucket)
    if args.delete_bucket is None:
        return
    if args.delete_bucket != bucket:
        parser.error("Bucket confirmation failed")
    empty(boto3.client("s3"), bucket, args.account)
    cfn.delete_stack(StackName=stack["StackId"])
    cfn.get_waiter("stack_delete_complete").wait(StackName=stack["StackId"])


if __name__ == "__main__":
    main()
