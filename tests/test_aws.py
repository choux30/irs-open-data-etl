from unittest.mock import Mock

import pytest

from aws.stack import template
from aws.teardown import empty
from src.load_aws import upload
from src.load_local import TABLES, export


def test_stack(populated, tmp_path):
    export(populated, tmp_path, "2026-11")
    resources = template(
        {t: tmp_path / f"curated/{t}/extract_month=2026-11/part.parquet" for t in TABLES}
    )["Resources"]
    cfg = resources["Queries"]["Properties"]["WorkGroupConfiguration"]
    assert cfg["BytesScannedCutoffPerQuery"] == 100000000 and cfg["EnforceWorkGroupConfiguration"]
    assert resources["Lake"]["Properties"]["VersioningConfiguration"]["Status"] == "Enabled"
    assert sum(r["Type"] == "AWS::Glue::Table" for r in resources.values()) == 7


def test_teardown_versions():
    s3 = Mock()
    s3.list_object_versions.side_effect = [
        {
            "Versions": [{"Key": "raw/a", "VersionId": "a"}],
            "DeleteMarkers": [{"Key": "raw/a", "VersionId": "b"}],
        },
        {},
    ]
    s3.delete_objects.return_value = {}
    empty(s3, "test", "123456789012")
    assert len(s3.delete_objects.call_args.kwargs["Delete"]["Objects"]) == 2


def test_teardown_refuses_unrelated_data():
    s3 = Mock()
    s3.list_object_versions.return_value = {"Versions": [{"Key": "other/a", "VersionId": "a"}]}
    with pytest.raises(ValueError):
        empty(s3, "test", "123456789012")
    s3.delete_objects.assert_not_called()


def test_conditional_upload(tmp_path):
    path = tmp_path / "file"
    path.write_text("fixture")
    client = Mock()
    upload(client, "sample", "123456789012", {"raw/file": path})
    opts = client.put_object.call_args.kwargs
    assert opts["IfNoneMatch"] == "*" and opts["ExpectedBucketOwner"] == "123456789012"
