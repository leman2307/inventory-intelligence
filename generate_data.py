
import numpy as np
import pandas as pd

from pathlib import Path


def generate_synthetic_data(days=365, seed=42):

    rng = np.random.default_rng(seed)

    dates = pd.date_range(
        start="2026-01-01",
        periods=days,
        freq="D"
    )

    records = []

    for i, current_date in enumerate(dates):

        # Base daily consumption in ml
        base_demand = 8000

        # Weekly seasonality
        day_of_week = current_date.day_of_week

        if day_of_week >= 5:
            weekly_factor = 1.30
        elif day_of_week == 4:
            weekly_factor = 1.15
        else:
            weekly_factor = 1.0

        # Gradual increase in demand
        trend = i * 5

        # Random daily fluctuations
        noise = rng.normal(0, 700)

        # Occasional unusual demand spikes
        is_spike = rng.random() < 0.03

        spike = (
            rng.uniform(2000, 5000)
            if is_spike
            else 0
        )

        consumption = (
            base_demand * weekly_factor
            + trend
            + noise
            + spike
        )

        consumption = max(0, consumption)

        records.append({
            "date": current_date,
            "product_name": "Milk",
            "consumption": round(consumption, 2),
            "unit": "ml",
            "data_source": "synthetic",
            "is_simulated_spike": int(is_spike)
        })

    return pd.DataFrame(records)


if __name__ == "__main__":

    df = generate_synthetic_data()

    output_path = Path("data/synthetic_consumption.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(output_path, index=False)

    print("\n--- Dataset Generated ---")
    print("Rows:", len(df))
    print("Columns:", len(df.columns))

    print("\n--- First 10 Rows ---")
    print(df.head(10).to_string(index=False))

    print("\n--- Statistical Summary ---")
    print(df["consumption"].describe())

    print("\n--- Missing Values ---")
    print(df.isnull().sum())

    print("\n--- Simulated Demand Spikes ---")
    print(df["is_simulated_spike"].sum())

    print("\nDataset saved to:", output_path)
