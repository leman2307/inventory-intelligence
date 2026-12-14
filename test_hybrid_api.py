
import pytest

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


@pytest.fixture
def demo_payload():

    return {
        "current_stock": 28000,
        "minimum_threshold": 5000,
        "forecast_days": 7
    }


def test_demo_endpoint(demo_payload):

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 200

    assert response.json()["mode"] == "demo"


def test_demo_response_structure(demo_payload):

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    data = response.json()

    assert "rule_based_insights" in data

    assert "ml_forecast" in data

    assert "ml_inventory_insights" in data


def test_negative_stock(demo_payload):

    demo_payload["current_stock"] = -500

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 422


def test_negative_threshold(demo_payload):

    demo_payload["minimum_threshold"] = -100

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 422


def test_invalid_forecast_days(demo_payload):

    demo_payload["forecast_days"] = 0

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 422


def test_excessive_forecast_days(demo_payload):

    demo_payload["forecast_days"] = 31

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 422


def test_unauthorized_live_request(monkeypatch):

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY",
        "test-key"
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        }
    )

    assert response.status_code == 401


def test_invalid_api_key():

    response = client.get(
        "/businesses/2/items/2/intelligence",
        headers={
            "X-API-Key": "wrong-key"
        }
    )

    assert response.status_code == 401

def test_legacy_endpoint_removed():

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        }
    )

    assert response.status_code == 404


import requests

from unittest.mock import Mock


LIVE_URL = "/businesses/2/items/2/intelligence"

AUTH_HEADERS = {
    "Authorization": "Bearer test-token"
}


def test_unauthorized_live_request():

    response = client.get(LIVE_URL)

    assert response.status_code == 401


def test_invalid_auth_scheme():

    response = client.get(
        LIVE_URL,
        headers={
            "Authorization": "Basic invalid"
        }
    )

    assert response.status_code == 401


def test_old_api_key_rejected():

    response = client.get(
        LIVE_URL,
        headers={"X-API-Key": "test-key"}
    )

    assert response.status_code == 401


def test_authorized_live_request(monkeypatch):

    payload = {
        "method": "none",
        "history_days": 0,
        "unit": "ml",
        "daily_forecast": [],
        "days_left": None,
        "unusual_use": None,
        "suggested_purchase": None
    }

    mock = Mock(return_value=payload)

    monkeypatch.setattr(
        "main.generate_item_intelligence",
        mock
    )

    response = client.get(
        LIVE_URL,
        headers=AUTH_HEADERS
    )

    assert response.status_code == 200
    assert response.json() == payload

    mock.assert_called_once_with(
        token="test-token",
        business_id=2,
        inventory_id=2,
        target_days=7,
        lead_days=1
    )


@pytest.mark.parametrize(
    "url",
    [
        "/businesses/-1/items/2/intelligence",
        "/businesses/2/items/0/intelligence",
        LIVE_URL + "?target_days=0",
        LIVE_URL + "?target_days=91",
        LIVE_URL + "?lead_days=-1",
        LIVE_URL + "?lead_days=31"
    ]
)
def test_invalid_parameters(url):

    response = client.get(
        url,
        headers=AUTH_HEADERS
    )

    assert response.status_code == 422


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["version"] == "3.0.0"


def test_demo_internal_error(
    monkeypatch, demo_payload
):

    def raise_error(**kwargs):
        raise RuntimeError("Simulated error")

    monkeypatch.setattr(
        "main.generate_demo_intelligence",
        raise_error
    )

    response = client.post(
        "/intelligence/demo",
        json=demo_payload
    )

    assert response.status_code == 500


@pytest.mark.parametrize(
    "error, expected_status",
    [
        (requests.Timeout(), 504),
        (requests.ConnectionError(), 503),
        (RuntimeError("Unexpected error"), 500)
    ]
)
def test_live_service_errors(
    monkeypatch, error, expected_status
):

    mock = Mock(side_effect=error)

    monkeypatch.setattr(
        "main.generate_item_intelligence",
        mock
    )

    response = client.get(
        LIVE_URL,
        headers=AUTH_HEADERS
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "erp_status, expected_status",
    [
        (401, 401),
        (403, 403),
        (404, 404),
        (500, 502)
    ]
)
def test_erp_http_errors(
    monkeypatch, erp_status, expected_status
):

    erp_response = requests.Response()
    erp_response.status_code = erp_status

    mock = Mock(
        side_effect=requests.HTTPError(
            response=erp_response
        )
    )

    monkeypatch.setattr(
        "main.generate_item_intelligence",
        mock
    )

    response = client.get(
        LIVE_URL,
        headers=AUTH_HEADERS
    )

    assert response.status_code == expected_status
