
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

from unittest.mock import Mock
from intelligence import generate_live_intelligence


def test_live_intelligence(monkeypatch):

    mock_client = Mock()

    mock_client.get_inventory.return_value = {
        "id": 2,
        "productName": "Milk",
        "currentQuantity": 28000,
        "minimumStockThreshold": 5000,
        "unit": "ml"
    }

    mock_client.get_consumption.return_value = {
        "inventoryId": 2,
        "unit": "ml",
        "daily": []
    }

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda: mock_client
    )

    result = generate_live_intelligence(2, 2)

    assert result["mode"] == "live"
    assert result["data_source"] == "erp"
    assert result["business_id"] == 2
    assert result["inventory_id"] == 2

    assert result["ml_forecast"] is None
    assert result["ml_inventory_insights"] is None

    assert result["rule_based_insights"][
        "current_stock"
    ] == 28000

    mock_client.login.assert_called_once()

    mock_client.get_inventory.assert_called_once_with(
        2, 2
    )


def test_live_critical_stock(monkeypatch):

    mock_client = Mock()

    mock_client.get_inventory.return_value = {
        "id": 2,
        "productName": "Milk",
        "currentQuantity": 3000,
        "minimumStockThreshold": 5000,
        "unit": "ml"
    }

    mock_client.get_consumption.return_value = {
        "inventoryId": 2,
        "unit": "ml",
        "daily": []
    }

    monkeypatch.setattr(
        "intelligence.ERPClient",
        lambda: mock_client
    )

    result = generate_live_intelligence(2, 2)

    assert result["rule_based_insights"][
        "stock_status"
    ]["status"] == "CRITICAL"

    assert result["ml_forecast"] is None
