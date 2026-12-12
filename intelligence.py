
import json
import pandas as pd

from datetime import datetime, timezone, timedelta

from erp_client import ERPClient
from preprocessing import prepare_insight_data
from rules import generate_insights
from predict import load_model, forecast_demand
from ml_inventory import calculate_ml_inventory_insights


def generate_live_intelligence(
    business_id,
    inventory_id
):

    client = ERPClient()
    client.login()

    today = datetime.now(timezone.utc).date()

    start_date = today - timedelta(days=30)

    inventory = client.get_inventory(
        business_id,
        inventory_id
    )

    consumption = client.get_consumption(
        business_id,
        inventory_id,
        start_date.isoformat(),
        today.isoformat()
    )

    prepared_data = prepare_insight_data(
        inventory,
        consumption,
        analysis_date=today
    )

    observed_days = len(prepared_data["history"])

    # Conservative safeguard:
    # daily coverage has not yet been verified.
    prepared_data["history"] = []

    rule_insights = generate_insights(
        **prepared_data
    )

    return {
        "mode": "live",
        "data_source": "erp",
        "business_id": business_id,
        "inventory_id": inventory_id,
        "analysis_date": today.isoformat(),
        "observed_history_days": observed_days,

        "rule_based_insights": rule_insights,

        "ml_forecast": None,

        "ml_inventory_insights": None,

        "message": (
            "Historical coverage is not verified. "
            "Live predictive recommendations are disabled."
        )
    }


def generate_demo_intelligence(
    current_stock=28000,
    minimum_threshold=5000,
    forecast_days=7
):

    history = pd.read_csv(
        "data/synthetic_consumption.csv",
        parse_dates=["date"]
    )

    history = history.sort_values(
        "date"
    ).reset_index(drop=True)

    # Use the last observed day as the analysis day.
    today_consumption = float(
        history["consumption"].iloc[-1]
    )

    # Use the previous 30 days for rule-based analysis.
    historical_consumption = (
        history["consumption"]
        .iloc[:-1]
        .tail(30)
        .tolist()
    )

    rule_insights = generate_insights(
        product_name="Milk",
        current_stock=current_stock,
        minimum_threshold=minimum_threshold,
        history=historical_consumption,
        today_consumption=today_consumption,
        unit="ml",
        target_days=forecast_days
    )

    model_bundle = load_model()

    forecast = forecast_demand(
        history,
        model_bundle,
        days=forecast_days
    )

    ml_insights = calculate_ml_inventory_insights(
        current_stock,
        minimum_threshold,
        forecast
    )

    return {
        "mode": "demo",

        "data_source": "synthetic",

        "analysis_date": (
            history["date"].iloc[-1]
            .strftime("%Y-%m-%d")
        ),

        "rule_based_insights": rule_insights,

        "ml_forecast": forecast,

        "ml_inventory_insights": ml_insights,

        "message": (
            "Demonstration using synthetic consumption "
            "and simulated inventory values."
        )
    }


if __name__ == "__main__":

    print("\n--- Hybrid Intelligence Demo ---")

    result = generate_demo_intelligence()

    print(json.dumps(result, indent=4))
