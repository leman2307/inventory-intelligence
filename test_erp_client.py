
import pytest
import requests

from unittest.mock import Mock
from erp_client import ERPClient


@pytest.fixture
def erp_client(monkeypatch):

    monkeypatch.setenv(
        "ERP_BASE_URL", "http://localhost:8080"
    )

    monkeypatch.setenv(
        "ERP_EMAIL", "test@example.com"
    )

    monkeypatch.setenv(
        "ERP_PASSWORD", "test-password"
    )

    client = ERPClient()

    client.session = Mock()
    client.session.headers = {}

    return client


def mock_response(data):

    response = Mock()
    response.json.return_value = data

    return response


def test_login_success(erp_client):

    erp_client.session.post.return_value = mock_response({
        "accessToken": "fake-token",
        "user": {
            "id": 2,
            "email": "test@example.com"
        }
    })

    user = erp_client.login()

    assert user["id"] == 2

    assert erp_client.session.headers[
        "Authorization"
    ] == "Bearer fake-token"


def test_missing_credentials(erp_client):

    erp_client.email = None

    with pytest.raises(ValueError):
        erp_client.login()


def test_login_failure(erp_client):

    response = Mock()

    response.raise_for_status.side_effect = (
        requests.HTTPError("Unauthorized")
    )

    erp_client.session.post.return_value = response

    with pytest.raises(requests.HTTPError):
        erp_client.login()


def test_get_businesses(erp_client):

    erp_client.session.get.return_value = mock_response([
        {"id": 2, "name": "Test Restaurant"}
    ])

    result = erp_client.get_businesses()

    assert result[0]["id"] == 2


def test_list_inventory(erp_client):

    erp_client.session.get.return_value = mock_response({
        "content": [
            {"id": 2, "productName": "Milk"}
        ]
    })

    result = erp_client.list_inventory(2)

    assert result["content"][0]["productName"] == "Milk"

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/inventory",
        params={"page": 0, "size": 20},
        timeout=10
    )


def test_get_inventory(erp_client):

    erp_client.session.get.return_value = mock_response({
        "id": 2,
        "productName": "Milk",
        "currentQuantity": 28000
    })

    result = erp_client.get_inventory(2, 2)

    assert result["currentQuantity"] == 28000

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/inventory/2",
        params=None,
        timeout=10
    )


def test_get_consumption(erp_client):

    erp_client.session.get.return_value = mock_response({
        "inventoryId": 2,
        "daily": []
    })

    result = erp_client.get_consumption(
        2, 2, "2026-12-01", "2026-12-12"
    )

    assert result["inventoryId"] == 2

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/reports/consumption/2",
        params={
            "from": "2026-12-01",
            "to": "2026-12-12"
        },
        timeout=10
    )


def test_request_timeout(erp_client):

    erp_client.session.get.side_effect = (
        requests.Timeout()
    )

    with pytest.raises(requests.Timeout):
        erp_client.get_businesses()


def test_connection_error(erp_client):

    erp_client.session.get.side_effect = (
        requests.ConnectionError()
    )

    with pytest.raises(requests.ConnectionError):
        erp_client.get_businesses()


def test_http_error(erp_client):

    response = Mock()

    response.raise_for_status.side_effect = (
        requests.HTTPError()
    )

    erp_client.session.get.return_value = response

    with pytest.raises(requests.HTTPError):
        erp_client.get_inventory(2, 2)
