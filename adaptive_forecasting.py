
from datetime import timedelta

import pandas as pd


def average_forecast(history, future_dates):

    average = float(
        history["consumption"].mean()
    )

    return [average for _ in future_dates]


def weekday_forecast(history, future_dates):

    history = history.copy()

    history["weekday"] = (
        history["date"].dt.day_of_week
    )

    weekday_means = (
        history.groupby("weekday")["consumption"]
        .mean()
        .to_dict()
    )

    overall_mean = float(
        history["consumption"].mean()
    )

    return [
        float(
            weekday_means.get(
                day.weekday(),
                overall_mean
            )
        )
        for day in future_dates
    ]


def generate_baseline_forecast(
    history,
    analysis_date,
    forecast_days=7
):

    if forecast_days < 1:
        raise ValueError(
            "Forecast days must be positive"
        )

    history_days = len(history)

    if history_days < 7:
        return {
            "method": "none",
            "history_days": history_days,
            "daily_forecast": []
        }

    future_dates = [
        analysis_date + timedelta(days=i)
        for i in range(forecast_days)
    ]

    if history_days < 21:

        method = "average"

        predictions = average_forecast(
            history,
            future_dates
        )

    else:

        method = "weekday"

        predictions = weekday_forecast(
            history,
            future_dates
        )

    daily_forecast = [
        {
            "date": day.isoformat(),
            "quantity": round(
                max(0.0, quantity), 2
            )
        }
        for day, quantity in zip(
            future_dates,
            predictions
        )
    ]

    return {
        "method": method,
        "history_days": history_days,
        "daily_forecast": daily_forecast
    }

def generate_adaptive_forecast(
    business_id,
    inventory_id,
    history,
    analysis_date,
    forecast_days=7
):

    from model_cache import get_cached_model
    from live_forecasting import predict_live_model

    result = generate_baseline_forecast(
        history=history,
        analysis_date=analysis_date,
        forecast_days=forecast_days
    )

    if len(history) < 60:
        return result

    bundle = get_cached_model(
        business_id=business_id,
        inventory_id=inventory_id,
        history=history,
        analysis_date=analysis_date
    )

    future_dates = [
        analysis_date + timedelta(days=i)
        for i in range(forecast_days)
    ]

    method = bundle["method"]

    if method == "model":
        predictions = predict_live_model(
            bundle,
            future_dates
        )

    elif method == "average":
        predictions = average_forecast(
            history,
            future_dates
        )

    elif method == "weekday":
        predictions = weekday_forecast(
            history,
            future_dates
        )

    else:
        return result

    result["method"] = method

    result["daily_forecast"] = [
        {
            "date": day.isoformat(),
            "quantity": round(max(0.0, quantity), 2)
        }
        for day, quantity in zip(
            future_dates,
            predictions
        )
    ]

    return result