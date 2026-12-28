
import pytest
import main

from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


VALID_DATA = {
    "product_name": "Milk",
    "current_stock": 28000,
    "minimum_threshold": 5000,
    "history": [
        8000, 10000, 9000, 12000,
        11000, 10000, 10000
    ],
    "today_consumption": 14000,
    "unit": "ml"
}


@pytest.fixture(autouse=True)
def enable_demo_endpoints(monkeypatch):

    monkeypatch.setattr(
        main,
        "ENABLE_DEMO_ENDPOINTS",
        True
    )


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_insights_endpoint():

    response = client.post(
        "/insights",
        json=VALID_DATA
    )

    assert response.status_code == 200

    result = response.json()

    assert result["days_remaining"] == 2.8

    assert result["anomaly"]["is_anomaly"] is True

    assert result["purchase_recommendation"][
        "recommended_quantity"
    ] == 42000


def test_negative_stock():

    data = VALID_DATA.copy()
    data["current_stock"] = -5000

    response = client.post(
        "/insights",
        json=data
    )

    assert response.status_code == 422


def test_negative_history():

    data = VALID_DATA.copy()
    data["history"] = [10000, -5000, 8000]

    response = client.post(
        "/insights",
        json=data
    )

    assert response.status_code == 422


def test_missing_product_name():

    data = VALID_DATA.copy()
    del data["product_name"]

    response = client.post(
        "/insights",
        json=data
    )

    assert response.status_code == 422


def test_invalid_target_days():

    data = VALID_DATA.copy()
    data["target_days"] = 0

    response = client.post(
        "/insights",
        json=data
    )

    assert response.status_code == 422


def test_empty_history():

    data = VALID_DATA.copy()
    data["history"] = []

    response = client.post(
        "/insights",
        json=data
    )

    assert response.status_code == 200

    assert response.json()["days_remaining"] is None
