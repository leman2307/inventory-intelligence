
from datetime import date, datetime, timezone
from schemas import InsightRequest


def prepare_insight_data(
    inventory,
    consumption,
    analysis_date=None
):
    if analysis_date is None:
        analysis_date = datetime.now(timezone.utc).date()

    if inventory["id"] != consumption["inventoryId"]:
        raise ValueError("Inventory IDs do not match")

    if inventory["unit"] != consumption["unit"]:
        raise ValueError("Measurement units do not match")

    daily_records = sorted(
        consumption["daily"],
        key=lambda record: record["date"]
    )

    history = []
    today_consumption = 0.0

    for record in daily_records:

        record_date = date.fromisoformat(record["date"])
        consumed = float(record["consumed"])

        if record_date < analysis_date:
            history.append(consumed)

        elif record_date == analysis_date:
            today_consumption += consumed

    data = {
        "product_name": inventory["productName"],
        "current_stock": inventory["currentQuantity"],
        "minimum_threshold": inventory["minimumStockThreshold"],
        "history": history,
        "today_consumption": today_consumption,
        "unit": inventory["unit"]
    }

    validated_data = InsightRequest(**data)

    return validated_data.model_dump()
