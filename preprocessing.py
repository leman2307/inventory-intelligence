
import pandas as pd

from datetime import date, datetime
from datetime import timedelta
from zoneinfo import ZoneInfo


def prepare_training_data(
    inventory,
    consumption,
    analysis_date=None
):
    if inventory["id"] != consumption["inventoryId"]:
        raise ValueError("Inventory IDs do not match")

    if inventory["unit"] != consumption["unit"]:
        raise ValueError("Measurement units do not match")

    timezone = ZoneInfo(consumption["timeZone"])

    if analysis_date is None:
        analysis_date = datetime.now(timezone).date()

    tracked_since = datetime.fromisoformat(
        inventory["trackedSince"].replace("Z", "+00:00")
    ).astimezone(timezone)

    start_date = tracked_since.date()

    # Exclude the first day if tracking started
    # after midnight.
    if (
        tracked_since.hour != 0
        or tracked_since.minute != 0
        or tracked_since.second != 0
        or tracked_since.microsecond != 0
    ):
        start_date += timedelta(days=1)

    end_date = analysis_date - timedelta(days=1)

    report_start = date.fromisoformat(consumption["from"])
    report_end = date.fromisoformat(consumption["to"])

    start_date = max(start_date, report_start)
    end_date = min(end_date, report_end)

    if start_date > end_date:
        return pd.DataFrame(
            columns=["date", "consumption"]
        )

    calendar = pd.DataFrame({
        "date": pd.date_range(
            start=start_date,
            end=end_date,
            freq="D"
        )
    })

    daily = pd.DataFrame(
        consumption["daily"],
        columns=["date", "consumed"]
    )

    daily["date"] = pd.to_datetime(daily["date"])

    daily["consumed"] = pd.to_numeric(
        daily["consumed"],
        errors="raise"
    )

    if daily["date"].duplicated().any():
        raise ValueError("Duplicate consumption dates")

    if daily["consumed"].isna().any():
        raise ValueError("Missing consumption values")

    if (daily["consumed"] < 0).any():
        raise ValueError("Negative consumption values")

    calendar = calendar.merge(
        daily,
        on="date",
        how="left"
    )

    calendar["consumed"] = (
        calendar["consumed"].fillna(0.0)
    )

    stockout_days = pd.to_datetime(
        consumption["outOfStockDays"]
    )

    calendar = calendar[
        ~calendar["date"].isin(stockout_days)
    ]

    calendar = calendar.rename(
        columns={"consumed": "consumption"}
    )

    return calendar[
        ["date", "consumption"]
    ].reset_index(drop=True)

from datetime import date, datetime, timezone
from schemas import InsightRequest


def prepare_insight_data(
    inventory,
    consumption,
    analysis_date=None
):

    if analysis_date is None:
        analysis_date = datetime.now(
            timezone.utc
        ).date()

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

        record_date = date.fromisoformat(
            record["date"]
        )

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

    return InsightRequest(**data).model_dump()
