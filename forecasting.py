
import numpy as np
import pandas as pd
import joblib
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    mean_absolute_percentage_error,
    r2_score
)

from features import FEATURE_COLUMNS, TARGET_COLUMN


def evaluate_model(y_true, y_pred):

    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": np.sqrt(
            mean_squared_error(y_true, y_pred)
        ),
        "MAPE": mean_absolute_percentage_error(
            y_true, y_pred
        ) * 100,
        "R2": r2_score(y_true, y_pred)
    }


def train_models():

    # 1. Load the featured dataset
    df = pd.read_csv(
        "data/featured_consumption.csv",
        parse_dates=["date"]
    )

    df = df.sort_values("date").reset_index(drop=True)

    # 2. Chronological split
    split_index = int(len(df) * 0.8)

    train = df.iloc[:split_index].copy()
    test = df.iloc[split_index:].copy()

    X_train = train[FEATURE_COLUMNS]
    y_train = train[TARGET_COLUMN]

    X_test = test[FEATURE_COLUMNS]
    y_test = test[TARGET_COLUMN]

    print("\n--- Dataset Split ---")
    print("Training rows:", len(train))
    print("Testing rows:", len(test))

    print(
        "Training period:",
        train["date"].min().date(),
        "to",
        train["date"].max().date()
    )

    print(
        "Testing period:",
        test["date"].min().date(),
        "to",
        test["date"].max().date()
    )

    # 3. Define machine learning models
    models = {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        )
    }

    results = {}
    predictions = {}

    # 4. Moving Average baseline
    baseline_predictions = (
        test["rolling_mean_7"].to_numpy()
    )

    predictions["Moving Average"] = baseline_predictions

    results["Moving Average"] = evaluate_model(
        y_test,
        baseline_predictions
    )

    # 5. Train and evaluate ML models
    for name, model in models.items():

        print(f"\nTraining {name}...")

        model.fit(X_train, y_train)

        y_pred = model.predict(X_test)

        # Consumption cannot be negative
        y_pred = np.maximum(y_pred, 0)

        predictions[name] = y_pred

        results[name] = evaluate_model(
            y_test,
            y_pred
        )

    # 6. Compare model performance
    results_df = pd.DataFrame(results).T

    results_df = results_df.sort_values("MAE")

    print("\n--- Model Comparison ---")
    print(results_df.round(4).to_string())

    best_name = results_df.index[0]

    print("\nBest model by MAE:", best_name)

    # 7. Create output directories
    models_dir = Path("models")
    reports_dir = Path("reports")
    figures_dir = reports_dir / "figures"

    models_dir.mkdir(exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    # 8. Save evaluation results
    results_df.to_csv(
        reports_dir / "model_comparison.csv"
    )

    # 9. Save fitted ML models
    for name, model in models.items():

        filename = (
            name.lower().replace(" ", "_")
            + ".joblib"
        )

        joblib.dump(
            model,
            models_dir / filename
        )

    # 10. Save model selection information
    model_bundle = {
        "model_name": best_name,
        "model": models.get(best_name),
        "feature_columns": FEATURE_COLUMNS,
        "data_source": "synthetic",
        "unit": "ml",
        "product_name": "Milk",
        "training_start": train["date"].min(),
        "training_end": train["date"].max(),
        "evaluation_type": "one_step_ahead",

        # New metadata
        "feature_origin": (
            df["date"].iloc[0]
            - pd.Timedelta(
                days=int(df["day_index"].iloc[0])
            )
        ).strftime("%Y-%m-%d"),

        "model_version": "2.0.0",
        "training_data_source": "synthetic"
    }

    joblib.dump(
        model_bundle,
        models_dir / "best_model.joblib"
    )

    # 11. Save predictions
    prediction_df = pd.DataFrame({
        "date": test["date"].to_numpy(),
        "actual": y_test.to_numpy()
    })

    for name, values in predictions.items():
        prediction_df[name] = values

    prediction_df.to_csv(
        reports_dir / "test_predictions.csv",
        index=False
    )

    # 12. Actual vs predicted visualization
    plt.figure(figsize=(14, 6))

    plt.plot(
        test["date"],
        y_test,
        color="black",
        linewidth=2,
        label="Actual consumption"
    )

    for name, values in predictions.items():

        plt.plot(
            test["date"],
            values,
            alpha=0.8,
            label=name
        )

    plt.title("Actual vs Predicted Milk Consumption")
    plt.xlabel("Date")
    plt.ylabel("Consumption (ml)")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        figures_dir / "actual_vs_predicted.png",
        dpi=150
    )

    plt.close()

    # 13. Random Forest feature importance
    importance = pd.Series(
        models["Random Forest"].feature_importances_,
        index=FEATURE_COLUMNS
    ).sort_values()

    plt.figure(figsize=(10, 6))

    importance.plot(kind="barh")

    plt.title("Random Forest Feature Importance")
    plt.xlabel("Importance")
    plt.tight_layout()

    plt.savefig(
        figures_dir / "feature_importance.png",
        dpi=150
    )

    plt.close()

    print("\n--- Feature Importance ---")
    print(importance.sort_values(ascending=False))

    print("\n--- Model Metadata ---")
    print("Model version:", model_bundle["model_version"])
    print("Feature origin:", model_bundle["feature_origin"])
    print("Number of features:", len(FEATURE_COLUMNS))

    print("\n--- Training Completed ---")
    print("Models saved to:", models_dir)
    print("Reports saved to:", reports_dir)


if __name__ == "__main__":
    train_models()
