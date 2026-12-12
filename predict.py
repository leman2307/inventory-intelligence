
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path

from features import FEATURE_COLUMNS


def load_model(model_path="models/demo_model.joblib"):

    return joblib.load(model_path)



def build_future_features(
    history,
    forecast_date,
    feature_origin=None
):

    consumption = history["consumption"]

    day_of_week = forecast_date.day_of_week

    if feature_origin is None:
        feature_origin = history["date"].min()

    feature_origin = pd.Timestamp(feature_origin)

    features = {
        "day_of_week": day_of_week,

        "is_weekend": int(day_of_week >= 5),

        "day_index": (
            forecast_date - feature_origin
        ).days,

        "lag_1": consumption.iloc[-1],

        "lag_7": consumption.iloc[-7],

        "lag_14": consumption.iloc[-14],

        "rolling_mean_7": consumption.tail(7).mean(),

        "rolling_mean_14": consumption.tail(14).mean(),

        "rolling_std_7": consumption.tail(7).std()
    }

    return pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS
    )



def forecast_demand(history, model_bundle, days=7):

    history = history[
        ["date", "consumption"]
    ].copy()

    history["date"] = pd.to_datetime(
        history["date"]
    )

    history = history.sort_values(
        "date"
    ).reset_index(drop=True)

    if not 1 <= days <= 365:
        raise ValueError(
            "Forecast days must be between 1 and 365"
        )

    if len(history) < 14:
        raise ValueError(
            "At least 14 historical days are required"
        )

    if history["date"].isna().any():
        raise ValueError("Invalid historical dates")

    if history["date"].duplicated().any():
        raise ValueError("Duplicate historical dates")

    if not history["date"].diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all():
        raise ValueError("Missing historical dates")

    values = history["consumption"].to_numpy(
        dtype=float
    )

    if not np.isfinite(values).all():
        raise ValueError("Invalid consumption values")

    if (values < 0).any():
        raise ValueError("Negative consumption values")
    history["consumption"] = values

    model = model_bundle["model"]

    model_name = model_bundle["model_name"]

    forecasts = []

    for _ in range(days):

        forecast_date = (
            history["date"].iloc[-1]
            + pd.Timedelta(days=1)
        )

        X_future = build_future_features(
           history,
           forecast_date,
           feature_origin=model_bundle["feature_origin"]
)

        if model_name == "Moving Average":

            prediction = float(
                X_future["rolling_mean_7"].iloc[0]
            )

        else:

            prediction = float(
                model.predict(X_future)[0]
            )

        if not np.isfinite(prediction):
            raise ValueError("Invalid model prediction")

        prediction = max(0, prediction)

        forecasts.append({
            "date": forecast_date.strftime("%Y-%m-%d"),
            "predicted_consumption": round(
                prediction, 2
            )
        })

        new_row = pd.DataFrame([{
            "date": forecast_date,
            "consumption": prediction
        }])

        history = pd.concat(
            [history, new_row],
            ignore_index=True
        )

    total_demand = sum(
        item["predicted_consumption"]
        for item in forecasts
    )

    return {
        "product_name": model_bundle["product_name"],
        "model_name": model_name,
        "data_source": model_bundle["data_source"],
        "unit": model_bundle["unit"],
        "forecast_days": days,
        "total_predicted_demand": round(
            total_demand, 2
        ),
        "average_predicted_daily_demand": round(
            total_demand / days, 2
        ),
        "daily_forecast": forecasts
    }


if __name__ == "__main__":

    history = pd.read_csv(
        "data/synthetic_consumption.csv",
        parse_dates=["date"]
    )

    model_bundle = load_model()

    result = forecast_demand(
        history,
        model_bundle,
        days=7
    )

    print("\n--- Seven-Day Demand Forecast ---")

    print(json.dumps(result, indent=4))

    output_path = Path(
        "reports/seven_day_forecast.json"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(output_path, "w") as file:
        json.dump(result, file, indent=4)

    print("\nForecast saved to:", output_path)
