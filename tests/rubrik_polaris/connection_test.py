import pytest
import os

from rubrik_polaris.common.connection import ERROR_MESSAGES
from conftest import util_load_json, BASE_URL

QUERY_NAME = "cdm_cluster_location"


def test_query_raw_when_valid_values_are_provided(requests_mock, client):
    """ Test case scenario when valid values are provided """
    from rubrik_polaris.common.connection import _query_raw

    expected_response = util_load_json(
        os.path.join(os.path.dirname(os.path.realpath(__file__)), "test_data/query_result.json")
    )

    requests_mock.post(BASE_URL + "/graphql", json=expected_response)
    response = _query_raw(client, raw_query=None, operation_name=None, variables={}, timeout=60)

    assert response == expected_response

    graphql_file = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "test_data/raw_query.graphql"), 'r')\
        .read()
    raw_query = """{}""".format(graphql_file)
    response = _query_raw(client, raw_query=raw_query, operation_name=None, variables={}, timeout=60)

    assert response == expected_response


RSC_ERROR = {
    "data": None,
    "errors": [{
        "message": "INTERNAL: invalid status transition",
        "path": ["awsNativeProtectionAccountAdd"],
        "extensions": {
            "code": 500,
            "trace": {"operation": "/api/graphql", "traceId": "9D7LJciYbUSaTTaLQuJcMA==", "spanId": "+oIjDLvf/Ow="},
        },
    }],
}


def test_query_raw_error_reports_trace_id(requests_mock, client):
    from rubrik_polaris.common.connection import _query_raw
    requests_mock.post(BASE_URL + "/graphql", json=RSC_ERROR)
    with pytest.raises(Exception) as e:
        _query_raw(client, raw_query="query { a }", operation_name=None, variables={}, timeout=60)
    assert "Trace at '9D7LJciYbUSaTTaLQuJcMA=='" in str(e.value)
    assert "spanId" not in str(e.value)
    assert "invalid status transition" in str(e.value)


@pytest.mark.parametrize("error", [
    {"message": "Validation error of type FieldUndefined"},
    {"message": "Validation error of type FieldUndefined", "extensions": {"classification": "ValidationError"}},
    {"message": "Validation error of type FieldUndefined", "extensions": {"code": 400}},
])
def test_query_raw_error_without_trace_keeps_message(requests_mock, client, error):
    from rubrik_polaris.common.connection import _query_raw
    requests_mock.post(BASE_URL + "/graphql", json={"data": None, "errors": [error]}, status_code=400)
    with pytest.raises(Exception) as e:
        _query_raw(client, raw_query="query { a }", operation_name=None, variables={}, timeout=60)
    assert "Validation error of type FieldUndefined" in str(e.value)
    assert "Trace at 'N/A'" in str(e.value)
