
import joblib
import pandas as pd

from pathlib import Path

from sklearn.base import clone

from features import FEATURE_COLUMNS, TARGET_COLUMN


def finalize_model():

    df = pd.read_csv(
        "data/featured_consumption.csv",
        parse_dates=["date"]
    )

    df = df.sort_values(
        "date"
    ).reset_index(drop=True)

    # Load the evaluated model
    evaluation_bundle = joblib.load(
        "models/best_model.joblib"
    )

    # Create a fresh, unfitted model
    model = clone(
        evaluation_bundle["model"]
    )

    # Train using all available synthetic observations
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    model.fit(X, y)

    # Preserve the original metadata
    final_bundle = {
        **evaluation_bundle,

        "model": model,

        "model_version": "2.1.0",

        "training_start": df["date"].min(),

        "training_end": df["date"].max(),

        "training_rows": len(df),

        "model_purpose": "synthetic_demo",

        "evaluation_type": (
            "refitted_after_model_selection"
        ),

        "evaluation_model_version": (
            evaluation_bundle["model_version"]
        )
    }

    output_path = Path(
        "models/demo_model.joblib"
    )

    joblib.dump(
        final_bundle,
        output_path
    )

    print("\n--- Final Demo Model ---")

    print(
        "Model:",
        final_bundle["model_name"]
    )

    print(
        "Version:",
        final_bundle["model_version"]
    )

    print("Training rows:", len(df))

    print(
        "Training start:",
        df["date"].min().date()
    )

    print(
        "Training end:",
        df["date"].max().date()
    )

    print(
        "Feature origin:",
        final_bundle["feature_origin"]
    )

    print("Number of features:", len(FEATURE_COLUMNS))

    print("Data source: synthetic")

    print("\nModel saved to:", output_path)


if __name__ == "__main__":
    finalize_model()
