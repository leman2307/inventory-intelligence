
import pandas as pd

from pathlib import Path


FEATURE_COLUMNS = [
    "day_of_week",
    "is_weekend",
    "day_index",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_7"
]

TARGET_COLUMN = "consumption"


def create_features(df):

    df = df.copy()

    # Prepare and sort dates
    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values("date").reset_index(drop=True)

    # Validate daily time series
    if df["date"].duplicated().any():
        raise ValueError("Duplicate dates detected")

    if not df["date"].diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all():
        raise ValueError("Missing dates detected")

    if df["consumption"].isna().any():
        raise ValueError("Missing consumption values")

    if (df["consumption"] < 0).any():
        raise ValueError("Negative consumption detected")

    # Calendar features
    df["day_of_week"] = df["date"].dt.day_of_week

    df["is_weekend"] = (
        df["day_of_week"] >= 5
    ).astype(int)


    df["day_index"] = (
        df["date"] - df["date"].min()
    ).dt.days

    # Lag features
    df["lag_1"] = df["consumption"].shift(1)

    df["lag_7"] = df["consumption"].shift(7)

    df["lag_14"] = df["consumption"].shift(14)

    # Rolling features
    previous_consumption = df["consumption"].shift(1)

    df["rolling_mean_7"] = (
        previous_consumption.rolling(7).mean()
    )

    df["rolling_mean_14"] = (
        previous_consumption.rolling(14).mean()
    )

    df["rolling_std_7"] = (
        previous_consumption.rolling(7).std()
    )

    # Remove rows without enough historical data
    df = df.dropna(
        subset=FEATURE_COLUMNS + [TARGET_COLUMN]
    ).reset_index(drop=True)

    return df


if __name__ == "__main__":

    df = pd.read_csv(
        "data/synthetic_consumption.csv"
    )

    featured_df = create_features(df)

    output_path = Path("data/featured_consumption.csv")

    featured_df.to_csv(output_path, index=False)

    print("\n--- Feature Engineering Completed ---")

    print("Original rows:", len(df))
    print("Processed rows:", len(featured_df))
    print("Removed rows:", len(df) - len(featured_df))

    print("\n--- Feature Columns ---")

    for feature in FEATURE_COLUMNS:
        print(feature)

    print("\n--- First 5 Rows ---")

    print(
        featured_df[
            ["date"] + FEATURE_COLUMNS + [TARGET_COLUMN]
        ].head().to_string(index=False, float_format="%.2f")
    )

    print("\n--- Missing Feature Values ---")

    print(featured_df[FEATURE_COLUMNS].isnull().sum())

    print("\nDataset saved to:", output_path)

import numpy as np


LIVE_FEATURE_COLUMNS = [
    "day_index",
    "day_of_week",
    "is_weekend",
    "weekday_sin",
    "weekday_cos"
]


def create_live_features(dates, origin):

    dates = pd.DatetimeIndex(
        pd.to_datetime(dates)
    )

    origin = pd.Timestamp(origin)

    weekday = dates.day_of_week

    features = pd.DataFrame({
        "day_index": (dates - origin).days,
        "day_of_week": weekday,
        "is_weekend": (weekday >= 5).astype(int),
        "weekday_sin": np.sin(
            2 * np.pi * weekday / 7
        ),
        "weekday_cos": np.cos(
            2 * np.pi * weekday / 7
        )
    })

    return features[LIVE_FEATURE_COLUMNS]
