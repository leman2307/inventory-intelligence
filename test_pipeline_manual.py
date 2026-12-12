
import json

from datetime import datetime, timezone, timedelta
from erp_client import ERPClient
from preprocessing import prepare_insight_data
from rules import generate_insights


def main():

    client = ERPClient()
    client.login()

    print("\n--- ERP Connection Successful ---")

    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=30)

    inventory = client.get_inventory(
        business_id=2,
        inventory_id=2
    )

    consumption = client.get_consumption(
        business_id=2,
        inventory_id=2,
        start_date=start_date.isoformat(),
        end_date=today.isoformat()
    )

    print("\n--- Raw Inventory Data ---")
    print(json.dumps(inventory, indent=4))

    print("\n--- Raw Consumption Data ---")
    print(json.dumps(consumption, indent=4))

    prepared_data = prepare_insight_data(
        inventory,
        consumption,
        analysis_date=today
    )

    print("\n--- Preprocessed Data ---")
    print(json.dumps(prepared_data, indent=4))

    insights = generate_insights(**prepared_data)

    print("\n--- Generated Insights ---")
    print(json.dumps(insights, indent=4))


if __name__ == "__main__":
    main()
