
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


def test_invalid_api_key(monkeypatch):

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY",
        "test-key"
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        },
        headers={
            "X-API-Key": "wrong-key"
        }
    )

    assert response.status_code == 401


def test_missing_api_configuration(monkeypatch):

    monkeypatch.delenv(
        "INTELLIGENCE_API_KEY",
        raising=False
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        }
    )

    assert response.status_code == 503


def test_authorized_live_request(monkeypatch):

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY",
        "test-key"
    )

    def mock_live_intelligence(
        business_id,
        inventory_id
    ):

        return {
            "mode": "live",
            "data_source": "erp",
            "business_id": business_id,
            "inventory_id": inventory_id,
            "ml_forecast": None,
            "ml_inventory_insights": None
        }

    monkeypatch.setattr(
        "main.generate_live_intelligence",
        mock_live_intelligence
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        },
        headers={
            "X-API-Key": "test-key"
        }
    )

    assert response.status_code == 200

    assert response.json()["mode"] == "live"


def test_invalid_business_id(monkeypatch):

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY",
        "test-key"
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": -1,
            "inventory_id": 2
        },
        headers={
            "X-API-Key": "test-key"
        }
    )

    assert response.status_code == 422

import requests


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["version"] == "2.0.0"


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

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY", "test-key"
    )

    def raise_error(*args, **kwargs):
        raise error

    monkeypatch.setattr(
        "main.generate_live_intelligence",
        raise_error
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        },
        headers={"X-API-Key": "test-key"}
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "erp_status, expected_status",
    [
        (403, 403),
        (404, 404),
        (401, 502),
        (500, 502)
    ]
)
def test_erp_http_errors(
    monkeypatch, erp_status, expected_status
):

    monkeypatch.setenv(
        "INTELLIGENCE_API_KEY", "test-key"
    )

    def raise_error(*args, **kwargs):

        response = requests.Response()
        response.status_code = erp_status

        raise requests.HTTPError(
            response=response
        )

    monkeypatch.setattr(
        "main.generate_live_intelligence",
        raise_error
    )

    response = client.get(
        "/intelligence/live",
        params={
            "business_id": 2,
            "inventory_id": 2
        },
        headers={"X-API-Key": "test-key"}
    )

    assert response.status_code == expected_status
