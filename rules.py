import json
def calculate_average_consumption(history):
    if not history:
        return 0.0

    return sum(history) / len(history)


def predict_stock_depletion(current_stock, history):
    if current_stock == 0:
        return 0.0

    average = calculate_average_consumption(history)

    if average == 0:
        return None

    days_remaining = current_stock / average

    return round(days_remaining, 2)

def detect_anomaly(history, today_consumption, threshold=20):
    average = calculate_average_consumption(history)

    if average == 0:
        return {
            "is_anomaly": None,
            "deviation_percentage": None,
            "message": "Insufficient consumption history"
        }

    deviation = (
        (today_consumption - average) / average
    ) * 100

    is_anomaly = deviation > threshold

    if is_anomaly:
        message = "Unusually high consumption detected"
    else:
        message = "Consumption within upper threshold"

    return {
        "is_anomaly": is_anomaly,
        "deviation_percentage": round(deviation, 2),
        "message": message
    }

def recommend_purchase(current_stock, history, target_days=7):
    average = calculate_average_consumption(history)

    if average == 0:
        return {
            "expected_demand": None,
            "recommended_quantity": None,
            "target_days": target_days,
            "message": "Insufficient consumption history"
        }

    expected_demand = average * target_days

    recommended_quantity = max(
        0, expected_demand - current_stock
    )

    if recommended_quantity > 0:
        message = "Additional stock purchase recommended"
    else:
        message = "Current stock is sufficient"

    return {
        "expected_demand": round(expected_demand, 2),
        "recommended_quantity": round(recommended_quantity, 2),
        "target_days": target_days,
        "message": message
    }


def check_stock_status(
    current_stock,
    minimum_threshold,
    history
):
    days_remaining = predict_stock_depletion(
        current_stock, history
    )

    if current_stock == 0:
        status = "OUT_OF_STOCK"
        message = "Product is out of stock"

    elif current_stock <= minimum_threshold:
        status = "CRITICAL"
        message = "Stock is at or below minimum threshold"

    elif days_remaining is None:
        status = "UNKNOWN"
        message = "Insufficient consumption history"

    elif days_remaining <= 1:
        status = "CRITICAL"
        message = "Product may run out within 24 hours"

    elif days_remaining <= 3:
        status = "WARNING"
        message = "Product may run out within 3 days"

    else:
        status = "HEALTHY"
        message = "Stock level is sufficient"

    return {
        "status": status,
        "days_remaining": days_remaining,
        "message": message
    }

def generate_insights(
    product_name,
    current_stock,
    minimum_threshold,
    history,
    today_consumption,
    unit,
    target_days=7,
    anomaly_threshold=20
):
    average = calculate_average_consumption(history)

    stock_status = check_stock_status(
        current_stock,
        minimum_threshold,
        history
    )

    anomaly = detect_anomaly(
        history,
        today_consumption,
        anomaly_threshold
    )

    purchase = recommend_purchase(
        current_stock,
        history,
        target_days
    )

    return {
        "product_name": product_name,
        "unit": unit,
        "current_stock": current_stock,
        "minimum_threshold": minimum_threshold,
        "average_daily_consumption": round(average, 2),
        "history_days": len(history),
        "today_consumption": today_consumption,
        "days_remaining": stock_status["days_remaining"],
        "stock_status": stock_status,
        "anomaly": anomaly,
        "purchase_recommendation": purchase
    }

if __name__ == "__main__":
    history = [8000, 10000, 9000, 12000,
               11000, 10000, 10000]

    current_stock = 28000

    average = calculate_average_consumption(history)
    days = predict_stock_depletion(current_stock, history)

    print("Product: Milk")
    print("Current stock:", current_stock, "ml")
    print("Average daily consumption:", average, "ml")
    print("Days remaining:", days)
    today_consumption = 14000

    anomaly = detect_anomaly(
        history,
        today_consumption
    )

    print("\n--- Anomaly Detection ---")
    print("Today's consumption:", today_consumption, "ml")
    print("Anomaly detected:", anomaly["is_anomaly"])
    print("Deviation:", anomaly["deviation_percentage"], "%")
    print("Message:", anomaly["message"])
    
    purchase = recommend_purchase(
        current_stock,
        history,
        target_days=7
    )

    print("\n--- Purchase Recommendation ---")
    print("Target days:", purchase["target_days"])
    print("Expected demand:", purchase["expected_demand"], "ml")
    print("Recommended purchase:", purchase["recommended_quantity"], "ml")
    print("Message:", purchase["message"])
    minimum_threshold = 5000

    stock_alert = check_stock_status(
        current_stock,
        minimum_threshold,
        history
    )

    print("\n--- Stock Status ---")
    print("Current stock:", current_stock, "ml")
    print("Minimum threshold:", minimum_threshold, "ml")
    print("Status:", stock_alert["status"])
    print("Message:", stock_alert["message"])
    
    insights = generate_insights(
        product_name="Milk",
        current_stock=28000,
        minimum_threshold=5000,
        history=history,
        today_consumption=14000,
        unit="ml"
    )

    print("\n--- Unified Intelligence Report ---")
    print(json.dumps(insights, indent=4))


import math


def detect_unusual_use(history, sigma_multiplier=2.0):

    if len(history) < 8:
        return None

    history = history.sort_values("date")

    # Latest completed valid day
    observed = float(
        history["consumption"].iloc[-1]
    )

    # Earlier days form the reference history
    reference = history["consumption"].iloc[:-1]

    mean = float(reference.mean())

    std = float(reference.std(ddof=1))

    threshold = mean + sigma_multiplier * std

    percent = (
        ((observed - mean) / mean) * 100
        if mean > 0
        else None
    )

    return {
        "is_unusual": bool(observed > threshold),
        "percent": (
            round(percent, 2)
            if percent is not None
            else None
        )
    }


def calculate_days_left(
    current_stock,
    daily_forecast
):

    if current_stock <= 0:
        return 0.0

    if not daily_forecast:
        return None

    remaining = float(current_stock)

    for day_index, forecast in enumerate(
        daily_forecast
    ):

        demand = float(forecast["quantity"])

        if demand <= 0:
            continue

        if remaining <= demand:

            days_left = (
                day_index + remaining / demand
            )

            return round(days_left, 2)

        remaining -= demand

    # Stock does not run out within
    # the available forecast horizon.
    return None


def calculate_suggested_purchase(
    current_stock,
    minimum_stock,
    history,
    daily_forecast,
    target_days=7,
    lead_days=1
):

    if len(history) < 7:
        return None

    horizon = target_days + lead_days

    if horizon < 1:
        raise ValueError("Invalid forecast horizon")

    if len(daily_forecast) < horizon:
        raise ValueError("Insufficient forecast horizon")

    expected_demand = sum(
        float(day["quantity"])
        for day in daily_forecast[:horizon]
    )

    daily_std = float(
        history["consumption"].std(ddof=1)
    )

    safety_margin = (
        1.65
        * daily_std
        * math.sqrt(horizon)
    )

    suggested_purchase = max(
        0.0,
        expected_demand
        + safety_margin
        + minimum_stock
        - current_stock
    )

    return round(suggested_purchase, 2)
