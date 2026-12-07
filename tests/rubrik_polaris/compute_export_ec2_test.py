import pytest

VPCS = [{
    "id": "vpc-1",
    "name": "main",
    "securityGroups": [{"id": "sg-1", "name": "web"}, {"id": "sg-2", "name": "db"}],
    "subnets": [{"id": "subnet-1", "name": "a", "availabilityZone": "us-east-1a"}],
}]


@pytest.fixture()
def ec2_client(client, monkeypatch):
    sent = {}

    def fake_query(name, variables):
        if name == "compute_aws_region_vpcs":
            return VPCS
        if name == "compute_export_ec2":
            sent["variables"] = variables
            return {"data": {"taskchainUuid": "job-1"}}
        raise AssertionError("unexpected query {}".format(name))

    enums = {
        "AwsNativeRegion": ["US_EAST_1"],
        "AwsNativeEc2InstanceType": ["M5_LARGE", "T2_MICRO"],
    }
    monkeypatch.setattr(client, "_query", fake_query)
    monkeypatch.setattr(client, "get_enum_values", lambda name: enums[name])
    monkeypatch.setattr(client, "_get_account_map_aws", lambda: {
        "123456789012": {"id": "acct-uuid", "status": "CONNECTED"},
    })
    monkeypatch.setattr(client, "_get_snapshot", lambda snapshot_id: {
        "snappableId": "ec2-1", "isCorrupted": False, "isDeletedFromSource": False, "isExpired": False,
    })
    monkeypatch.setattr(client, "get_compute_ec2", lambda object_id: {
        "instanceType": "T2_MICRO", "instanceName": "source-name",
    })
    return client, sent


def _export(client, **overrides):
    args = {
        "snapshot_id": "snap-1",
        "aws_account_number": "123456789012",
        "aws_region": "US_EAST_1",
        "aws_vpc": "vpc-1",
        "aws_security_groups": ["sg-1", "sg-2"],
        "aws_subnet": "subnet-1",
    }
    args.update(overrides)
    return client.submit_compute_export_ec2(**args)


def test_export_ec2_sends_requested_values(ec2_client):
    client, sent = ec2_client
    _export(client, aws_instance_type="M5_LARGE", aws_instance_name="restored", copy_tags=False, use_replica=True)
    assert sent["variables"] == {
        "snapshot_id": "snap-1",
        "account_id": "acct-uuid",
        "security_group_ids": ["sg-1", "sg-2"],
        "subnet_id": "subnet-1",
        "region": "US_EAST_1",
        "instance_name": "restored",
        "instance_type": "M5_LARGE",
        "copy_tags": False,
        "use_replica": True,
    }


def test_export_ec2_defaults_to_source_instance(ec2_client):
    client, sent = ec2_client
    _export(client)
    assert sent["variables"]["instance_name"] == "source-name"
    assert sent["variables"]["instance_type"] == "T2_MICRO"
    assert sent["variables"]["copy_tags"] is True
    assert sent["variables"]["use_replica"] is False


def test_export_ec2_rejects_unknown_security_group(ec2_client):
    from rubrik_polaris.exceptions import ValidationException
    client, sent = ec2_client
    with pytest.raises(ValidationException):
        _export(client, aws_security_groups=["sg-9"])
    assert "variables" not in sent
