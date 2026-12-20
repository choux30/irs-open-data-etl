"""Generate CloudFormation locally from the actual Parquet types."""

import duckdb

from src.load_local import TABLES


def ref(name):
    return {"Ref": name}


def sub(value):
    return {"Fn::Sub": value}


def resource(kind, **props):
    return {"Type": "AWS::" + kind, "Properties": props}


def statement(actions, resources):
    return {"Effect": "Allow", "Action": actions, "Resource": resources}


def table_resource(name, path):
    columns = duckdb.execute(
        "DESCRIBE SELECT * FROM read_parquet(?,hive_partitioning=false)", [str(path)]
    ).fetchall()
    types = {
        "VARCHAR": "string",
        "BIGINT": "bigint",
        "DATE": "date",
        "DOUBLE": "double",
        "INTEGER": "int",
    }
    base = "s3://${Lake}/curated/" + name + "/"
    parquet = "org.apache.hadoop.hive.ql.io.parquet."
    desc = {
        "Columns": [{"Name": c[0], "Type": types[c[1]]} for c in columns],
        "Location": sub(base),
        "InputFormat": parquet + "MapredParquetInputFormat",
        "OutputFormat": parquet + "MapredParquetOutputFormat",
        "SerdeInfo": {"SerializationLibrary": parquet + "serde.ParquetHiveSerDe"},
    }
    params = {
        "classification": "parquet",
        "projection.enabled": "true",
        "projection.extract_month.type": "date",
        "projection.extract_month.format": "yyyy-MM",
        "projection.extract_month.range": "2020-01,NOW",
        "projection.extract_month.interval": "1",
        "projection.extract_month.interval.unit": "MONTHS",
        "storage.location.template": sub(base + "extract_month=${!extract_month}/"),
    }
    return resource(
        "Glue::Table",
        CatalogId=ref("AWS::AccountId"),
        DatabaseName=ref("Catalog"),
        TableInput={
            "Name": name,
            "TableType": "EXTERNAL_TABLE",
            "Parameters": params,
            "StorageDescriptor": desc,
            "PartitionKeys": [{"Name": "extract_month", "Type": "string"}],
        },
    )


def template(parts):
    lake = resource(
        "S3::Bucket",
        VersioningConfiguration={"Status": "Enabled"},
        BucketEncryption={
            "ServerSideEncryptionConfiguration": [
                {"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
            ]
        },
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "BlockPublicPolicy": True,
            "IgnorePublicAcls": True,
            "RestrictPublicBuckets": True,
        },
        LifecycleConfiguration={
            "Rules": [
                {
                    "Id": "RawArchive",
                    "Status": "Enabled",
                    "Prefix": "raw/",
                    "Transitions": [{"StorageClass": "STANDARD_IA", "TransitionInDays": 90}],
                },
                {
                    "Id": "ExpireResults",
                    "Status": "Enabled",
                    "Prefix": "results/",
                    "ExpirationInDays": 7,
                    "NoncurrentVersionExpiration": {"NoncurrentDays": 1},
                },
                {
                    "Id": "ResultMarkers",
                    "Status": "Enabled",
                    "Prefix": "results/",
                    "ExpiredObjectDeleteMarker": True,
                },
            ]
        },
    )
    group = resource(
        "Athena::WorkGroup",
        Name="eo-bmf-limited",
        RecursiveDeleteOption=True,
        WorkGroupConfiguration={
            "EnforceWorkGroupConfiguration": True,
            "BytesScannedCutoffPerQuery": 100000000,
            "ResultConfiguration": {
                "OutputLocation": sub("s3://${Lake}/results/"),
                "EncryptionConfiguration": {"EncryptionOption": "SSE_S3"},
            },
        },
    )
    catalog = resource(
        "Glue::Database",
        CatalogId=ref("AWS::AccountId"),
        DatabaseInput={"Name": "eo_bmf"},
    )
    arn = "arn:${AWS::Partition}:"
    region = ":${AWS::Region}:${AWS::AccountId}:"
    bucket = arn + "s3:::${Lake}"
    glue = arn + "glue" + region
    policy = resource(
        "IAM::ManagedPolicy",
        PolicyDocument={
            "Version": "2012-10-17",
            "Statement": [
                statement(["s3:ListBucket", "s3:GetBucketLocation"], [sub(bucket)]),
                statement(
                    ["s3:GetObject", "s3:PutObject"],
                    [sub(bucket + "/" + prefix + "/*") for prefix in ("raw", "curated", "results")],
                ),
                statement(
                    ["s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"],
                    [sub(bucket + "/results/*")],
                ),
                statement(["s3:ListBucketMultipartUploads"], [sub(bucket)]),
                statement(
                    [
                        "glue:GetDatabase",
                        "glue:GetTable",
                        "glue:GetPartitions",
                        "glue:GetPartition",
                        "glue:GetTables",
                    ],
                    [sub(glue + s) for s in ("catalog", "database/eo_bmf", "table/eo_bmf/*")],
                ),
                statement(
                    [
                        "athena:GetWorkGroup",
                        "athena:StartQueryExecution",
                        "athena:GetQueryExecution",
                        "athena:GetQueryResults",
                        "athena:StopQueryExecution",
                    ],
                    [sub(arn + "athena" + region + "workgroup/${Queries}")],
                ),
            ],
        },
    )
    resources = {"Lake": lake, "Catalog": catalog, "Queries": group, "OperatorPolicy": policy}
    for name in TABLES:
        resources["Table" + name.title().replace("_", "")] = table_resource(name, parts[name])
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Resources": resources,
        "Outputs": {key: {"Value": ref(key)} for key in ("Lake", "Queries", "OperatorPolicy")},
    }
