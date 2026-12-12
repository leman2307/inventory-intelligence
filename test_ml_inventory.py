
import pytest

from ml_inventory import (
    calculate_ml_inventory_insights
)


@pytest.fixture
def forecast():

    return {
        "model_name": "Linear Regression",
        "data_source": "synthetic",
        "unit": "ml",

        "daily_forecast": [
            {
                "date": "2027-01-01",
                "predicted_consumption": 10000
            },
            {
                "date": "2027-01-02",
                "predicted_consumption": 10000
            },
            {
                "date": "2027-01-03",
                "predicted_consumption": 10000
            }
        ]
    }


def test_total_demand(forecast):

    result = calculate_ml_inventory_insights(
        28000, 5000, forecast
    )

    assert result["total_predicted_demand"] == 30000


def test_purchase_recommendation(forecast):

    result = calculate_ml_inventory_insights(
        28000, 5000, forecast
    )

    assert result["recommended_purchase"] == 7000


def test_depletion_day(forecast):

    result = calculate_ml_inventory_insights(
        28000, 5000, forecast
    )

    assert result["depletion_day"] == 3

    assert result["depletion_date"] == "2027-01-03"


def test_unmet_demand(forecast):

    result = calculate_ml_inventory_insights(
        28000, 5000, forecast
    )

    assert result["projected_unmet_demand"] == 2000


def test_sufficient_stock(forecast):

    result = calculate_ml_inventory_insights(
        50000, 5000, forecast
    )

    assert result["recommended_purchase"] == 0

    assert result["risk_level"] == "HEALTHY"

    assert result["depletion_day"] is None


def test_final_stock(forecast):

    result = calculate_ml_inventory_insights(
        50000, 5000, forecast
    )

    assert result["projected_final_stock"] == 20000


def test_out_of_stock(forecast):

    result = calculate_ml_inventory_insights(
        0, 5000, forecast
    )

    assert result["risk_level"] == "OUT_OF_STOCK"

    assert result["depletion_day"] == 0


def test_critical_stock(forecast):

    result = calculate_ml_inventory_insights(
        4000, 5000, forecast
    )

    assert result["risk_level"] == "CRITICAL"


def test_warning_status(forecast):

    result = calculate_ml_inventory_insights(
        28000, 5000, forecast
    )

    assert result["risk_level"] == "WARNING"


def test_negative_stock(forecast):

    with pytest.raises(ValueError):

        calculate_ml_inventory_insights(
            -100, 5000, forecast
        )


def test_negative_threshold(forecast):

    with pytest.raises(ValueError):

        calculate_ml_inventory_insights(
            28000, -5000, forecast
        )


def test_empty_forecast(forecast):

    forecast["daily_forecast"] = []

    with pytest.raises(ValueError):

        calculate_ml_inventory_insights(
            28000, 5000, forecast
        )


def test_negative_predicted_demand(forecast):

    forecast["daily_forecast"][0][
        "predicted_consumption"
    ] = -100

    with pytest.raises(ValueError):

        calculate_ml_inventory_insights(
            28000, 5000, forecast
        )
