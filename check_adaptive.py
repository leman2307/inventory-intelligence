
import json
import logging
import time

from datetime import datetime
from zoneinfo import ZoneInfo
from getpass import getpass

from erp_client import ERPClient

from preprocessing import prepare_training_data

from adaptive_forecasting import (
    generate_adaptive_forecast
)


logging.basicConfig(
    level=logging.INFO
)


token = getpass("JWT token: ")


with ERPClient(token) as client:

    inventory = client.get_inventory(3, 3)

    consumption = client.get_consumption(
        3,
        3,
        "2026-09-15",
        "2026-12-14"
    )


today = datetime.now(
    ZoneInfo(consumption["timeZone"])
).date()


history = prepare_training_data(
    inventory,
    consumption,
    analysis_date=today
)


for i in range(2):

    start = time.perf_counter()

    result = generate_adaptive_forecast(
        business_id=3,
        inventory_id=3,
        history=history,
        analysis_date=today,
        forecast_days=7
    )

    elapsed = time.perf_counter() - start

    print(f"\nRequest {i + 1}")

    print(
        f"Execution time: {elapsed:.4f} seconds"
    )

    print(
        json.dumps(result, indent=2)
    )


print("\nTesting history-based fallbacks:")


for days in [3, 10, 30, 82]:

    result = generate_adaptive_forecast(
        business_id=3,
        inventory_id=3,
        history=history.tail(days),
        analysis_date=today,
        forecast_days=7
    )

    print(
        f"History: {days} days"
        f" -> Method: {result['method']}"
    )
