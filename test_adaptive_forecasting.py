
import pandas as pd
import pytest

from datetime import date
from adaptive_forecasting import generate_baseline_forecast
from live_forecasting import train_best_model
from model_cache import get_cached_model, clear_model_cache


def make_history(days, consumption=1000):
    return pd.DataFrame({
        "date": pd.date_range(
            start="2026-01-01",
            periods=days,
            freq="D"
        ),
        "consumption": [float(consumption)] * days
    })


@pytest.mark.parametrize(
    "days, expected_method",
    [
        (0, "none"),
        (6, "none"),
        (7, "average"),
        (20, "average"),
        (21, "weekday"),
        (59, "weekday")
    ]
)
def test_forecasting_thresholds(days, expected_method):
    history = make_history(days)

    result = generate_baseline_forecast(
        history,
        date(2026, 4, 1),
        forecast_days=7
    )

    assert result["method"] == expected_method
    assert result["history_days"] == days


def test_average_forecast():
    result = generate_baseline_forecast(
        make_history(10),
        date(2026, 4, 1),
        forecast_days=8
    )

    assert len(result["daily_forecast"]) == 8

    assert all(
        day["quantity"] == 1000
        for day in result["daily_forecast"]
    )


def test_model_fallback(monkeypatch):
    monkeypatch.setattr(
        "live_forecasting.backtest_models",
        lambda history: {
            "average": 100,
            "weekday": 90,
            "linear_regression": 120,
            "random_forest": 110
        }
    )

    result = train_best_model(make_history(60))

    assert result["method"] == "weekday"
    assert result["model"] is None


def test_model_selection(monkeypatch):
    monkeypatch.setattr(
        "live_forecasting.backtest_models",
        lambda history: {
            "average": 100,
            "weekday": 90,
            "linear_regression": 50,
            "random_forest": 80
        }
    )

    result = train_best_model(make_history(60))

    assert result["method"] == "model"
    assert result["model_name"] == "linear_regression"
    assert result["model"] is not None


@pytest.fixture
def mock_training(monkeypatch):
    clear_model_cache()
    calls = []

    def fake_train(history):
        calls.append(1)
        return {"method": "model"}

    monkeypatch.setattr(
        "model_cache.train_best_model",
        fake_train
    )

    yield calls

    clear_model_cache()


def test_cache_hit(mock_training):
    history = make_history(60)
    today = date(2026, 4, 1)

    first = get_cached_model(1, 1, history, today)
    second = get_cached_model(1, 1, history, today)

    assert first is second
    assert len(mock_training) == 1


def test_cache_business_isolation(mock_training):
    history = make_history(60)
    today = date(2026, 4, 1)

    get_cached_model(1, 1, history, today)
    get_cached_model(2, 1, history, today)

    assert len(mock_training) == 2


def test_cache_inventory_isolation(mock_training):
    history = make_history(60)
    today = date(2026, 4, 1)

    get_cached_model(1, 1, history, today)
    get_cached_model(1, 2, history, today)

    assert len(mock_training) == 2


def test_cache_daily_retraining(mock_training):
    history = make_history(60)

    get_cached_model(
        1, 1, history, date(2026, 4, 1)
    )

    get_cached_model(
        1, 1, history, date(2026, 4, 2)
    )

    assert len(mock_training) == 2


def test_cache_history_change(mock_training):
    today = date(2026, 4, 1)

    get_cached_model(
        1, 1, make_history(60, 1000), today
    )

    get_cached_model(
        1, 1, make_history(60, 2000), today
    )

    assert len(mock_training) == 2
