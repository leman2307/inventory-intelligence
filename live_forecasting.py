
import numpy as np

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.base import clone

from features import create_live_features

from adaptive_forecasting import (
    average_forecast,
    weekday_forecast
)


def get_candidate_models():

    return {
        "linear_regression": LinearRegression(),

        "random_forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=6,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        )
    }


def backtest_models(history):

    history = history.sort_values(
        "date"
    ).reset_index(drop=True)

    if len(history) < 60:
        raise ValueError(
            "At least 60 valid days are required"
        )

    origin = history["date"].iloc[0]

    models = get_candidate_models()

    predictions = {
        "average": [],
        "weekday": [],
        "linear_regression": [],
        "random_forest": []
    }

    actual_values = []

    initial_train_size = max(
        42,
        len(history) - 22
    )

    for start in range(
        initial_train_size,
        len(history),
        7
    ):

        train = history.iloc[:start]

        validation = history.iloc[
            start:start + 7
        ]

        future_dates = validation["date"]

        y_train = train["consumption"]

        actual_values.extend(
            validation["consumption"].tolist()
        )

        predictions["average"].extend(
            average_forecast(
                train,
                future_dates
            )
        )

        predictions["weekday"].extend(
            weekday_forecast(
                train,
                future_dates
            )
        )

        X_train = create_live_features(
            train["date"],
            origin
        )

        X_validation = create_live_features(
            future_dates,
            origin
        )

        for name, estimator in models.items():

            model = clone(estimator)

            model.fit(X_train, y_train)

            forecast = np.maximum(
                model.predict(X_validation),
                0
            )

            predictions[name].extend(
                forecast.tolist()
            )

    scores = {
        name: float(
            mean_absolute_error(
                actual_values,
                values
            )
        )
        for name, values in predictions.items()
    }

    return scores


def train_best_model(history):

    scores = backtest_models(history)

    candidates = get_candidate_models()

    best_name = min(
        candidates,
        key=lambda name: scores[name]
    )

    # ML must outperform the average baseline.
    best_baseline = min(
        ("average", "weekday"),
        key=lambda name: scores[name]
)

    if scores[best_name] >= scores[best_baseline]:
        return {
            "method": best_baseline,
            "model": None,
            "model_name": None,
            "origin": None,
            "scores": scores
    }

    history = history.sort_values(
        "date"
    ).reset_index(drop=True)

    origin = history["date"].iloc[0]

    X = create_live_features(
        history["date"],
        origin
    )

    y = history["consumption"]

    model = candidates[best_name]

    model.fit(X, y)

    return {
        "method": "model",
        "model": model,
        "model_name": best_name,
        "origin": origin,
        "scores": scores
    }


def predict_live_model(
    model_bundle,
    future_dates
):

    X = create_live_features(
        future_dates,
        model_bundle["origin"]
    )

    predictions = model_bundle["model"].predict(X)

    return np.maximum(
        predictions,
        0
    ).tolist()
