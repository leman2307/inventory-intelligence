
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path

from predict import forecast_demand
from forecasting import evaluate_model


def backtest_models(horizon=7):

    # Load original historical dataset
    history = pd.read_csv(
        "data/synthetic_consumption.csv",
        parse_dates=["date"]
    )

    history = history.sort_values(
        "date"
    ).reset_index(drop=True)

    # Load saved model metadata
    best_bundle = joblib.load(
        "models/best_model.joblib"
    )

    training_end = pd.Timestamp(
        best_bundle["training_end"]
    )

    # Load previously trained models
    models = {
        "Moving Average": None,

        "Linear Regression": joblib.load(
            "models/linear_regression.joblib"
        ),

        "Random Forest": joblib.load(
            "models/random_forest.joblib"
        )
    }

    results = {}
    all_predictions = []

    first_test_index = history.index[
        history["date"] > training_end
    ][0]

    for model_name, model in models.items():

        print(f"\nEvaluating {model_name}...")

        model_bundle = {
            **best_bundle,
            "model_name": model_name,
            "model": model
        }

        actual_values = []
        predicted_values = []

        for start in range(
            first_test_index,
            len(history) - horizon + 1,
            horizon
        ):

            # Only observations available
            # before the forecast begins
            available_history = history.iloc[
                :start
            ].copy()

            actual = history.iloc[
                start:start + horizon
            ]

            forecast = forecast_demand(
                available_history,
                model_bundle,
                days=horizon
            )

            for step, (_, row) in enumerate(
                actual.iterrows()
            ):

                predicted = forecast[
                    "daily_forecast"
                ][step]["predicted_consumption"]

                actual_value = float(
                    row["consumption"]
                )

                actual_values.append(actual_value)
                predicted_values.append(predicted)

                all_predictions.append({
                    "model": model_name,
                    "date": row["date"],
                    "forecast_origin": (
                        available_history["date"].iloc[-1]
                    ),
                    "forecast_step": step + 1,
                    "actual": actual_value,
                    "predicted": predicted
                })

        results[model_name] = evaluate_model(
            np.array(actual_values),
            np.array(predicted_values)
        )

        print(
            "Evaluated predictions:",
            len(actual_values)
        )

    # Compare performance
    results_df = pd.DataFrame(results).T
    results_df = results_df.sort_values("MAE")

    print("\n--- Seven-Day Model Comparison ---")
    print(results_df.round(4).to_string())

    best_name = results_df.index[0]

    print("\nBest seven-day model:", best_name)

    # Save evaluation results
    reports_dir = Path("reports")
    figures_dir = reports_dir / "figures"

    figures_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    results_df.to_csv(
        reports_dir / "multistep_comparison.csv"
    )

    predictions_df = pd.DataFrame(
        all_predictions
    )

    predictions_df.to_csv(
        reports_dir / "multistep_predictions.csv",
        index=False
    )

    # Evaluate error by forecast horizon
    predictions_df["absolute_error"] = (
        predictions_df["actual"]
        - predictions_df["predicted"]
    ).abs()

    horizon_errors = (
        predictions_df.groupby(
            ["forecast_step", "model"]
        )["absolute_error"]
        .mean()
        .unstack()
    )

    print("\n--- MAE by Forecast Horizon ---")
    print(horizon_errors.round(2).to_string())

    horizon_errors.to_csv(
        reports_dir / "horizon_errors.csv"
    )

    # Visualize errors by forecast horizon
    horizon_errors.plot(
        kind="line",
        marker="o",
        figsize=(10, 5)
    )

    plt.title("Forecast Error by Prediction Horizon")
    plt.xlabel("Forecast Day")
    plt.ylabel("MAE (ml)")
    plt.xticks(range(1, horizon + 1))
    plt.tight_layout()

    plt.savefig(
        figures_dir / "forecast_horizon_error.png",
        dpi=150
    )

    plt.close()

    print("\n--- Backtesting Completed ---")
    print("Reports saved to:", reports_dir)


if __name__ == "__main__":
    backtest_models()
