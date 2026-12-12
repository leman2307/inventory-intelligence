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