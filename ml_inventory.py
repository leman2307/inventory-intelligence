
import math


def calculate_ml_inventory_insights(
    current_stock,
    minimum_threshold,
    forecast
):

    current_stock = float(current_stock)
    minimum_threshold = float(minimum_threshold)

    if not all(
        math.isfinite(v) and v >= 0
        for v in [current_stock, minimum_threshold]
    ):
        raise ValueError("Invalid inventory values")

    daily_forecast = forecast["daily_forecast"]

    if not daily_forecast:
        raise ValueError("Forecast cannot be empty")

    remaining_stock = current_stock

    stock_projection = []

    depletion_day = 0 if current_stock == 0 else None

    depletion_date = None

    critical_stock_date = None

    total_demand = 0.0

    for day_number, record in enumerate(
        daily_forecast,
        start=1
    ):

        predicted_demand = float(
            record["predicted_consumption"]
        )

        if (
            not math.isfinite(predicted_demand)
            or predicted_demand < 0
        ):
            raise ValueError("Invalid predicted demand")

        total_demand += predicted_demand

        remaining_stock -= predicted_demand

        if (
            remaining_stock <= minimum_threshold
            and critical_stock_date is None
        ):
            critical_stock_date = record["date"]

        if (
            remaining_stock <= 0
            and depletion_day is None
        ):
            depletion_day = day_number
            depletion_date = record["date"]

        stock_projection.append({
            "date": record["date"],
            "predicted_consumption": round(
                predicted_demand, 2
            ),
            "projected_stock": round(
                max(0, remaining_stock), 2
            ),
            "cumulative_unmet_demand": round(
                max(0, -remaining_stock), 2
            )
        })

    recommended_purchase = max(
        0,
        total_demand
        + minimum_threshold
        - current_stock
    )

    if current_stock == 0:

        risk_level = "OUT_OF_STOCK"

    elif (
        current_stock <= minimum_threshold
        or depletion_day == 1
    ):

        risk_level = "CRITICAL"

    elif (
        depletion_day is not None
        or critical_stock_date is not None
    ):

        risk_level = "WARNING"

    else:

        risk_level = "HEALTHY"

    return {
        "forecast_model": forecast["model_name"],
        "data_source": forecast["data_source"],
        "unit": forecast["unit"],

        "current_stock": current_stock,

        "minimum_threshold": minimum_threshold,

        "total_predicted_demand": round(
            total_demand, 2
        ),

        "risk_level": risk_level,

        "depletion_day": depletion_day,

        "depletion_date": depletion_date,

        "critical_stock_date": critical_stock_date,

        "recommended_purchase": round(
            recommended_purchase, 2
        ),

        "projected_final_stock": round(
            max(0, remaining_stock), 2
        ),

        "projected_unmet_demand": round(
            max(0, -remaining_stock), 2
        ),

        "daily_stock_projection": stock_projection
    }
