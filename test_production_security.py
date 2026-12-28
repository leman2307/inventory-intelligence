
import pytest

from fastapi.testclient import TestClient

import main


client = TestClient(main.app)


@pytest.fixture
def production_mode(monkeypatch):

    monkeypatch.setattr(
        main,
        "ENABLE_DEMO_ENDPOINTS",
        False
    )


def test_insights_disabled_in_production(
    production_mode
):

    response = client.post(
        "/insights",
        json={
            "product_name": "Milk",
            "current_stock": 28000,
            "minimum_threshold": 5000,
            "history": [2000, 3000, 2500],
            "today_consumption": 2000,
            "unit": "ml"
        }
    )

    assert response.status_code == 404


def test_demo_disabled_in_production(
    production_mode
):

    response = client.post(
        "/intelligence/demo",
        json={
            "current_stock": 28000,
            "minimum_threshold": 5000,
            "forecast_days": 7
        }
    )

    assert response.status_code == 404


def test_health_available_in_production(
    production_mode
):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_live_endpoint_requires_jwt(
    production_mode
):

    response = client.get(
        "/businesses/1/items/1/intelligence"
    )

    assert response.status_code == 401


def test_insights_enabled_in_development(
    monkeypatch
):

    monkeypatch.setattr(
        main,
        "ENABLE_DEMO_ENDPOINTS",
        True
    )

    response = client.post(
        "/insights",
        json={
            "product_name": "Milk",
            "current_stock": 28000,
            "minimum_threshold": 5000,
            "history": [2000, 3000, 2500],
            "today_consumption": 2000,
            "unit": "ml"
        }
    )

    assert response.status_code == 200


def test_demo_enabled_in_development(
    monkeypatch
):

    monkeypatch.setattr(
        main,
        "ENABLE_DEMO_ENDPOINTS",
        True
    )

    response = client.post(
        "/intelligence/demo",
        json={
            "current_stock": 28000,
            "minimum_threshold": 5000,
            "forecast_days": 7
        }
    )

    assert response.status_code == 200
