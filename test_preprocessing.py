
import pytest

from datetime import date
from preprocessing import prepare_insight_data


@pytest.fixture
def inventory():
    return {
        "id": 2,
        "productName": "Milk",
        "currentQuantity": 28000,
        "minimumStockThreshold": 5000,
        "unit": "ml"
    }


@pytest.fixture
def consumption():
    return {
        "inventoryId": 2,
        "productName": "Milk",
        "unit": "ml",
        "daily": [
            {"date": "2026-12-10", "consumed": 8000},
            {"date": "2026-12-11", "consumed": 10000},
            {"date": "2026-12-12", "consumed": 2000}
        ]
    }


def test_inventory_mapping(inventory, consumption):
    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["product_name"] == "Milk"
    assert result["current_stock"] == 28000
    assert result["minimum_threshold"] == 5000
    assert result["unit"] == "ml"


def test_history_excludes_today(inventory, consumption):
    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["history"] == [8000, 10000]


def test_today_consumption(inventory, consumption):
    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["today_consumption"] == 2000


def test_empty_consumption(inventory, consumption):
    consumption["daily"] = []

    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["history"] == []
    assert result["today_consumption"] == 0


def test_mismatched_inventory_id(inventory, consumption):
    consumption["inventoryId"] = 99

    with pytest.raises(ValueError):
        prepare_insight_data(
            inventory, consumption, date(2026, 12, 12)
        )


def test_mismatched_units(inventory, consumption):
    consumption["unit"] = "kg"

    with pytest.raises(ValueError):
        prepare_insight_data(
            inventory, consumption, date(2026, 12, 12)
        )


def test_chronological_sorting(inventory, consumption):
    consumption["daily"].reverse()

    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["history"] == [8000, 10000]


def test_future_dates_excluded(inventory, consumption):
    consumption["daily"].append({
        "date": "2026-12-13",
        "consumed": 50000
    })

    result = prepare_insight_data(
        inventory, consumption, date(2026, 12, 12)
    )

    assert result["history"] == [8000, 10000]
    assert result["today_consumption"] == 2000


def test_negative_consumption(inventory, consumption):
    consumption["daily"][0]["consumed"] = -1000

    with pytest.raises(ValueError):
        prepare_insight_data(
            inventory, consumption, date(2026, 12, 12)
        )
