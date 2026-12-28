
from datetime import date
from unittest.mock import Mock

import pandas as pd
import pytest

import live_forecasting
import model_cache

from erp_client import ERPClient
from adaptive_forecasting import generate_adaptive_forecast


@pytest.fixture
def history():

    return pd.DataFrame({
        "date": pd.date_range(
            "2026-09-01",
            periods=90
        ),
        "consumption": [3000.0] * 90
    })


@pytest.mark.parametrize(
    "scores, expected_method",
    [
        (
            {
                "average": 600,
                "weekday": 250,
                "linear_regression": 350,
                "random_forest": 300
            },
            "weekday"
        ),
        (
            {
                "average": 200,
                "weekday": 300,
                "linear_regression": 350,
                "random_forest": 250
            },
            "average"
        ),
        (
            {
                "average": 600,
                "weekday": 250,
                "linear_regression": 350,
                "random_forest": 250
            },
            "weekday"
        ),
        (
            {
                "average": 600,
                "weekday": 250,
                "linear_regression": 350,
                "random_forest": 150
            },
            "model"
        )
    ]
)
def test_best_method_selection(
    monkeypatch,
    history,
    scores,
    expected_method
):

    monkeypatch.setattr(
        live_forecasting,
        "backtest_models",
        lambda data: scores
    )

    monkeypatch.setattr(
        live_forecasting,
        "get_candidate_models",
        lambda: {
            "linear_regression": Mock(),
            "random_forest": Mock()
        }
    )

    result = live_forecasting.train_best_model(
        history
    )

    assert result["method"] == expected_method

    if expected_method == "model":
        assert result["model_name"] == "random_forest"


@pytest.mark.parametrize(
    "method",
    ["average", "weekday"]
)
def test_adaptive_baseline_selection(
    monkeypatch,
    history,
    method
):

    monkeypatch.setattr(
        model_cache,
        "get_cached_model",
        lambda **kwargs: {
            "method": method
        }
    )

    result = generate_adaptive_forecast(
        business_id=1,
        inventory_id=1,
        history=history,
        analysis_date=date(2026, 12, 14),
        forecast_days=7
    )

    assert result["method"] == method

    assert len(result["daily_forecast"]) == 7

    assert all(
        day["quantity"] == 3000.0
        for day in result["daily_forecast"]
    )


def test_custom_erp_timeout(monkeypatch):

    monkeypatch.setenv(
        "ERP_TIMEOUT",
        "120"
    )

    with ERPClient("fake-token") as client:

        assert client.timeout == 120.0

        client.session.get = Mock()

        response = client.session.get.return_value
        response.status_code = 200
        response.json.return_value = []

        client.get_businesses()

        assert (
            client.session.get.call_args.kwargs["timeout"]
            == 120.0
        )
