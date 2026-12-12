
import json
from datetime import date, timedelta
from erp_client import ERPClient


def main():
    client = ERPClient()

    print("\n--- Authentication ---")

    user = client.login()

    print("Login successful")
    print("User ID:", user["id"])

    print("\n--- Businesses ---")

    businesses = client.get_businesses()
    print(json.dumps(businesses, indent=4))

    print("\n--- Inventory ---")

    inventory = client.get_inventory(
        business_id=2,
        inventory_id=2
    )

    print(json.dumps(inventory, indent=4))

    print("\n--- Daily Consumption ---")

    today = date.today()
    start_date = today - timedelta(days=30)

    consumption = client.get_consumption(
        business_id=2,
        inventory_id=2,
        start_date=start_date.isoformat(),
        end_date=today.isoformat()
    )

    print(json.dumps(consumption, indent=4))


if __name__ == "__main__":
    main()
