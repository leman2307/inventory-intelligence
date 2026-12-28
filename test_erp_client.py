
import pytest
import requests

from unittest.mock import Mock
from erp_client import ERPClient


@pytest.fixture
def erp_client(monkeypatch):
    monkeypatch.setenv("ERP_TIMEOUT", "90")
    monkeypatch.setenv("ERP_BASE_URL", "http://localhost:8080")

    client = ERPClient("fake-token")

    original_headers = dict(
        client.session.headers
    )

    client.close()

    client.session = Mock()
    client.session.headers = original_headers

    return client


def mock_response(data):

    response = Mock()
    response.status_code = 200
    response.json.return_value = data

    return response


def test_jwt_header(erp_client):

    assert erp_client.session.headers[
        "Authorization"
    ] == "Bearer fake-token"


@pytest.mark.parametrize(
    "token", [None, "", "   "]
)
def test_missing_token(token):

    with pytest.raises(ValueError):

        ERPClient(token)


def test_get_businesses(erp_client):

    erp_client.session.get.return_value = (
        mock_response([
            {"id": 2, "name": "Restaurant"}
        ])
    )

    result = erp_client.get_businesses()

    assert result[0]["id"] == 2


def test_get_business(erp_client):

    erp_client.session.get.return_value = (
        mock_response({
            "id": 2,
            "timeZone": "Asia/Baku"
        })
    )

    result = erp_client.get_business(2)

    assert result["id"] == 2

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2",
        params=None,
        timeout=90,
        allow_redirects=False
    )


def test_list_inventory(erp_client):

    erp_client.session.get.return_value = (
        mock_response({
            "content": [
                {"id": 2, "productName": "Milk"}
            ]
        })
    )

    result = erp_client.list_inventory(2)

    assert result["content"][0]["productName"] == "Milk"

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/inventory",
        params={"page": 0, "size": 20},
        timeout=90,
        allow_redirects=False
    )


def test_get_inventory(erp_client):

    erp_client.session.get.return_value = (
        mock_response({
            "id": 2,
            "currentQuantity": 28000
        })
    )

    result = erp_client.get_inventory(2, 2)

    assert result["currentQuantity"] == 28000

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/inventory/2",
        params=None,
        timeout=90,
        allow_redirects=False
    )


def test_get_consumption(erp_client):

    erp_client.session.get.return_value = (
        mock_response({
            "inventoryId": 2,
            "daily": []
        })
    )

    result = erp_client.get_consumption(
        2, 2,
        "2026-12-01",
        "2026-12-12"
    )

    assert result["inventoryId"] == 2

    erp_client.session.get.assert_called_once_with(
        "http://localhost:8080/api/v1/businesses/2/reports/consumption/2",
        params={
            "from": "2026-12-01",
            "to": "2026-12-12"
        },
        timeout=90,
        allow_redirects=False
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


@pytest.mark.parametrize(
    "status", [401, 403, 404, 500]
)
def test_http_error(erp_client, status):

    response = requests.Response()
    response.status_code = status

    erp_client.session.get.return_value = response

    with pytest.raises(requests.HTTPError):

        erp_client.get_inventory(2, 2)


def test_redirect_rejected(erp_client):

    response = requests.Response()
    response.status_code = 302

    erp_client.session.get.return_value = response

    with pytest.raises(requests.HTTPError):

        erp_client.get_businesses()


def test_context_manager(erp_client):

    with erp_client as client:

        assert client is erp_client

    erp_client.session.close.assert_called_once()
