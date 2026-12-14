import pandas as pd

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from erp_client import ERPClient
from preprocessing import prepare_training_data

from rules import (
    generate_insights,
    detect_unusual_use,
    calculate_days_left,
    calculate_suggested_purchase
)

from predict import load_model, forecast_demand

from ml_inventory import calculate_ml_inventory_insights

from adaptive_forecasting import generate_adaptive_forecast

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


from zoneinfo import ZoneInfo

from preprocessing import prepare_training_data

from adaptive_forecasting import (
    generate_adaptive_forecast
)

from rules import (
    detect_unusual_use,
    calculate_days_left,
    calculate_suggested_purchase
)


def generate_item_intelligence(
    token,
    business_id,
    inventory_id,
    target_days=7,
    lead_days=1
):

    with ERPClient(token) as client:

        business = client.get_business(
            business_id
        )

        inventory = client.get_inventory(
            business_id,
            inventory_id
        )

        timezone = ZoneInfo(
            business["timeZone"]
        )

        today = datetime.now(timezone).date()

        tracked_since = datetime.fromisoformat(
            inventory["trackedSince"].replace(
                "Z", "+00:00"
            )
        ).astimezone(timezone)

        start_date = max(
            tracked_since.date(),
            today - timedelta(days=365)
        )

        consumption = client.get_consumption(
            business_id,
            inventory_id,
            start_date.isoformat(),
            today.isoformat()
        )

    if consumption["timeZone"] != business["timeZone"]:
        raise ValueError("Timezone mismatch")

    history = prepare_training_data(
        inventory,
        consumption,
        analysis_date=today
    )

    horizon = target_days + lead_days

    forecast = generate_adaptive_forecast(
        business_id=business_id,
        inventory_id=inventory_id,
        history=history,
        analysis_date=today,
        forecast_days=horizon
    )

    daily_forecast = forecast["daily_forecast"]

    current_stock = float(
        inventory["currentQuantity"]
    )

    minimum_stock = float(
        inventory["minimumStockThreshold"]
    )

    unusual_use = detect_unusual_use(
        history
    )

    days_left = calculate_days_left(
        current_stock,
        daily_forecast
    )

    suggested_purchase = calculate_suggested_purchase(
        current_stock=current_stock,
        minimum_stock=minimum_stock,
        history=history,
        daily_forecast=daily_forecast,
        target_days=target_days,
        lead_days=lead_days
    )

    return {
        "method": forecast["method"],
        "history_days": forecast["history_days"],
        "unit": inventory["unit"],
        "daily_forecast": daily_forecast,
        "days_left": days_left,
        "unusual_use": unusual_use,
        "suggested_purchase": suggested_purchase
    }
