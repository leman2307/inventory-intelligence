
from intelligence import generate_demo_intelligence


def test_demo_mode():

    result = generate_demo_intelligence()

    assert result["mode"] == "demo"

    assert result["data_source"] == "synthetic"


def test_rule_based_insights():

    result = generate_demo_intelligence()

    assert result["rule_based_insights"] is not None


def test_ml_forecast():

    result = generate_demo_intelligence()

    assert result["ml_forecast"] is not None


def test_ml_inventory_insights():

    result = generate_demo_intelligence()

    assert result["ml_inventory_insights"] is not None


def test_custom_inventory():

    result = generate_demo_intelligence(
        current_stock=100000,
        minimum_threshold=5000
    )

    assert result["ml_inventory_insights"][
        "recommended_purchase"
    ] == 0


def test_custom_forecast_days():

    result = generate_demo_intelligence(
        forecast_days=3
    )

    assert len(
        result["ml_forecast"]["daily_forecast"]
    ) == 3


def test_consistent_units():

    result = generate_demo_intelligence()

    rule_unit = result["rule_based_insights"]["unit"]

    ml_unit = result["ml_forecast"]["unit"]

    inventory_unit = result[
        "ml_inventory_insights"
    ]["unit"]

    assert rule_unit == ml_unit == inventory_unit


def test_consistent_data_source():

    result = generate_demo_intelligence()

    assert result["data_source"] == (
        result["ml_forecast"]["data_source"]
    )

    assert result["data_source"] == (
        result["ml_inventory_insights"]["data_source"]
    )


import pytest
import requests

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import MagicMock, Mock

from intelligence import generate_item_intelligence


def make_erp_client(days=10, stock=28000, demand=1000):

    today = datetime.now(
        ZoneInfo("Asia/Baku")
    ).date()

    start = today - timedelta(days=days)

    client = MagicMock()
    client.__enter__.return_value = client

    client.get_business.return_value = {
        "id": 2,
        "timeZone": "Asia/Baku"
    }

    client.get_inventory.return_value = {
        "id": 2,
        "productName": "Milk",
        "currentQuantity": stock,
        "minimumStockThreshold": 5000,
        "unit": "ml",
        "trackedSince": (
            start.isoformat() + "T00:00:00+04:00"
        )
    }

    client.get_consumption.return_value = {
        "inventoryId": 2,
        "unit": "ml",
        "timeZone": "Asia/Baku",
        "from": start.isoformat(),
        "to": today.isoformat(),
        "outOfStockDays": [],
        "daily": [
            {
                "date": (
                    start + timedelta(days=i)
                ).isoformat(),
                "consumed": demand
            }
            for i in range(days)
        ]
    }

    return client


def test_live_intelligence(monkeypatch):

    client = make_erp_client()

    factory = Mock(return_value=client)

    monkeypatch.setattr(
        "intelligence.ERPClient", factory
    )

    result = generate_item_intelligence(
        "test-token", 2, 2
    )

    assert result["method"] == "average"
    assert result["history_days"] == 10
    assert result["unit"] == "ml"
    assert len(result["daily_forecast"]) == 8

    factory.assert_called_once_with("test-token")

    client.get_business.assert_called_once_with(2)
    client.get_inventory.assert_called_once_with(2, 2)


def test_new_inventory(monkeypatch):

    client = make_erp_client(days=0)

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda token: client
    )

    result = generate_item_intelligence(
        "test-token", 2, 2
    )

    assert result["method"] == "none"
    assert result["history_days"] == 0
    assert result["daily_forecast"] == []
    assert result["suggested_purchase"] is None
    assert result["unusual_use"] is None
    assert result["days_left"] is None


def test_live_critical_stock(monkeypatch):

    client = make_erp_client(
        stock=500,
        demand=1000
    )

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda token: client
    )

    result = generate_item_intelligence(
        "test-token", 2, 2
    )

    assert result["days_left"] == 0.5
    assert result["suggested_purchase"] > 0


def test_stockout_exclusion(monkeypatch):

    client = make_erp_client()

    report = client.get_consumption.return_value

    report["outOfStockDays"] = [
        report["daily"][0]["date"]
    ]

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda token: client
    )

    result = generate_item_intelligence(
        "test-token", 2, 2
    )

    assert result["history_days"] == 9


def test_two_businesses(monkeypatch):

    first = make_erp_client(demand=1000)
    second = make_erp_client(demand=3000)

    second.get_business.return_value["id"] = 3
    second.get_inventory.return_value["id"] = 3
    second.get_consumption.return_value[
        "inventoryId"
    ] = 3

    factory = Mock(
        side_effect=[first, second]
    )

    monkeypatch.setattr(
        "intelligence.ERPClient", factory
    )

    result_a = generate_item_intelligence(
        "token-a", 2, 2
    )

    result_b = generate_item_intelligence(
        "token-b", 3, 3
    )

    assert result_a["daily_forecast"][0]["quantity"] == 1000
    assert result_b["daily_forecast"][0]["quantity"] == 3000

    assert result_a["suggested_purchase"] != (
        result_b["suggested_purchase"]
    )


def test_forbidden_business(monkeypatch):

    client = make_erp_client()

    response = requests.Response()
    response.status_code = 403

    client.get_business.side_effect = (
        requests.HTTPError(response=response)
    )

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda token: client
    )

    with pytest.raises(requests.HTTPError):

        generate_item_intelligence(
            "unauthorized-token", 3, 3
        )

    client.get_inventory.assert_not_called()
    client.get_consumption.assert_not_called()

@pytest.mark.parametrize(
    "inventory_age, expected_history_days",
    [
        (30, 30),
        (365, 365),
        (366, 365),
        (400, 365),
        (700, 365)
    ]
)
def test_history_date_limit(
    monkeypatch,
    inventory_age,
    expected_history_days
):

    client = make_erp_client(
        days=inventory_age
    )

    report = client.get_consumption.return_value

    today = datetime.fromisoformat(
        report["to"]
    ).date()

    expected_start = today - timedelta(
        days=expected_history_days
    )

    def limited_consumption(
        business_id,
        inventory_id,
        start_date,
        end_date
    ):

        start = str(start_date)
        end = str(end_date)

        return {
            **report,
            "from": start,
            "to": end,
            "daily": [
                day for day in report["daily"]
                if start <= day["date"] <= end
            ]
        }

    client.get_consumption.side_effect = (
        limited_consumption
    )

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda token: client
    )

    monkeypatch.setattr(
        "model_cache.train_best_model",
        lambda history: {"method": "average"}
    )

    result = generate_item_intelligence(
        "test-token", 2, 2
    )

    client.get_consumption.assert_called_once()

    args, kwargs = client.get_consumption.call_args

    requested_start = kwargs.get(
        "start_date",
        args[2] if len(args) > 2 else None
    )

    requested_end = kwargs.get(
        "end_date",
        args[3] if len(args) > 3 else None
    )

    assert str(requested_start) == (
        expected_start.isoformat()
    )

    assert str(requested_end) == today.isoformat()

    assert result["history_days"] == (
        expected_history_days
    )

    requested_days = (
        today - expected_start
    ).days + 1

    assert requested_days <= 366
