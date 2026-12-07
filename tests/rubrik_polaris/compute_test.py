import pytest


@pytest.fixture()
def restore_client(client, monkeypatch):
    calls = {"query": [], "monitor": []}

    def fake_validate(**kwargs):
        client.mutation_name = kwargs.get("mutation_name")

    def fake_query(name, variables):
        calls["query"].append((name, variables))
        return {"data": {"taskchainUuid": "job-1"}}

    def fake_monitor(result):
        calls["monitor"].append(result)
        return {"status": "SUCCEEDED"}

    monkeypatch.setattr(client, "_validate", fake_validate)
    monkeypatch.setattr(client, "_query", fake_query)
    monkeypatch.setattr(client, "_monitor_task", fake_monitor)
    return client, calls


@pytest.mark.parametrize("method", [
    "submit_compute_restore_ec2",
    "submit_compute_restore_azure",
    "submit_compute_restore_gce",
])
def test_compute_restore_wait_false_does_not_monitor(restore_client, method):
    client, calls = restore_client
    result = getattr(client, method)("snap-1", wait=False)
    assert calls["monitor"] == []
    assert result == []


@pytest.mark.parametrize("method", [
    "submit_compute_restore_ec2",
    "submit_compute_restore_azure",
    "submit_compute_restore_gce",
])
def test_compute_restore_wait_true_monitors(restore_client, method):
    client, calls = restore_client
    result = getattr(client, method)("snap-1", wait=True)
    assert len(calls["monitor"]) == 1
    assert result == {"status": "SUCCEEDED"}


def test_compute_restore_gce_passes_options(restore_client):
    client, calls = restore_client
    client.submit_compute_restore_gce("snap-1", should_power_on=False, should_restore_tags=False)
    assert calls["query"][0][1] == {
        "snapshot_id": "snap-1",
        "should_power_on": False,
        "should_restore_tags": False,
    }
