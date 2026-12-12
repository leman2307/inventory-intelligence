
import pytest
import pandas as pd
import numpy as np

from predict import (
    load_model,
    forecast_demand,
    build_future_features
)

from features import FEATURE_COLUMNS


@pytest.fixture
def history():

    return pd.read_csv(
        "data/synthetic_consumption.csv",
        parse_dates=["date"]
    )


@pytest.fixture
def model_bundle():

    return load_model()


def test_forecast_length(history, model_bundle):

    result = forecast_demand(
        history, model_bundle, days=7
    )

    assert len(result["daily_forecast"]) == 7


def test_forecast_nonnegative(history, model_bundle):

    result = forecast_demand(history, model_bundle)

    for record in result["daily_forecast"]:

        assert record["predicted_consumption"] >= 0


def test_forecast_total(history, model_bundle):

    result = forecast_demand(history, model_bundle)

    expected_total = sum(
        record["predicted_consumption"]
        for record in result["daily_forecast"]
    )

    assert result["total_predicted_demand"] == (
        pytest.approx(expected_total)
    )


def test_forecast_dates(history, model_bundle):

    result = forecast_demand(history, model_bundle)

    expected_dates = pd.date_range(
        start=history["date"].max()
        + pd.Timedelta(days=1),
        periods=7
    )

    actual_dates = pd.to_datetime([
        record["date"]
        for record in result["daily_forecast"]
    ])

    assert list(actual_dates) == list(expected_dates)


def test_insufficient_history(history, model_bundle):

    with pytest.raises(ValueError):

        forecast_demand(
            history.head(10),
            model_bundle
        )


def test_invalid_forecast_days(history, model_bundle):

    with pytest.raises(ValueError):

        forecast_demand(
            history, model_bundle, days=0
        )


def test_negative_consumption(history, model_bundle):

    history.loc[0, "consumption"] = -100

    with pytest.raises(ValueError):

        forecast_demand(history, model_bundle)


def test_missing_dates(history, model_bundle):

    history = history.drop(index=10)

    with pytest.raises(ValueError):

        forecast_demand(history, model_bundle)


def test_duplicate_dates(history, model_bundle):

    history = pd.concat([
        history,
        history.iloc[[0]]
    ])

    with pytest.raises(ValueError):

        forecast_demand(history, model_bundle)


def test_nonfinite_consumption(history, model_bundle):

    history.loc[0, "consumption"] = np.inf

    with pytest.raises(ValueError):

        forecast_demand(history, model_bundle)



def test_feature_columns(history):

    next_date = (
        history["date"].max()
        + pd.Timedelta(days=1)
    )

    features = build_future_features(
        history, next_date
    )

    assert list(features.columns) == FEATURE_COLUMNS

    assert features.shape == (
        1, len(FEATURE_COLUMNS)
    )


def test_synthetic_data_label(history, model_bundle):

    result = forecast_demand(history, model_bundle)

    assert result["data_source"] == "synthetic"


def test_history_not_modified(history, model_bundle):

    original = history.copy(deep=True)

    forecast_demand(history, model_bundle)

    pd.testing.assert_frame_equal(
        history, original
    )
