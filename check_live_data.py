
from getpass import getpass
from erp_client import ERPClient
from preprocessing import prepare_training_data


token = getpass("JWT token: ")

with ERPClient(token) as client:

    inventory = client.get_inventory(3, 3)

    consumption = client.get_consumption(
        3,
        3,
        "2026-09-15",
        "2026-12-14"
    )

    df = prepare_training_data(
        inventory,
        consumption
    )

    print("\nFirst 10 rows:")
    print(df.head(10))

    print("\nLast 10 rows:")
    print(df.tail(10))

    print("\nDataset shape:")
    print(df.shape)

    print("\nStatistics:")
    print(df["consumption"].describe())

    print("\nMissing values:")
    print(df.isna().sum())

    print("\nStockout dates remaining:")
    print(
        df["date"].dt.strftime("%Y-%m-%d")
        .isin(consumption["outOfStockDays"])
        .sum()
    )
from adaptive_forecasting import generate_baseline_forecast
from datetime import datetime
from zoneinfo import ZoneInfo
import json

today = datetime.now(
    ZoneInfo(consumption["timeZone"])
).date()

result = generate_baseline_forecast(
    history=df,
    analysis_date=today,
    forecast_days=7
)

print("\nDataset shape:")
print(df.shape)

print("\nBaseline Forecast:")
print(json.dumps(result, indent=2))

from live_forecasting import (
    train_best_model,
    predict_live_model
)

from datetime import timedelta


bundle = train_best_model(df)

print("\nBacktesting results:")

for name, mae in bundle["scores"].items():

    print(f"{name}: MAE = {mae:.2f} ml")


print("\nSelected method:")
print(bundle["method"])

print("\nSelected model:")
print(bundle["model_name"])


if bundle["method"] == "model":

    future_dates = [
        today + timedelta(days=i)
        for i in range(7)
    ]

    predictions = predict_live_model(
        bundle,
        future_dates
    )

    print("\nML Forecast:")

    for day, quantity in zip(
        future_dates,
        predictions
    ):

        print(
            f"{day}: {quantity:.2f} ml"
        )
