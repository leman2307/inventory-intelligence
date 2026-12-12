
from schemas import InsightRequest
from pydantic import ValidationError


data = {
    "product_name": "Milk",
    "current_stock": 28000,
    "minimum_threshold": 5000,
    "history": [
        8000, 10000, 9000, 12000,
        11000, 10000, 10000
    ],
    "today_consumption": 14000,
    "unit": "ml"
}


print("--- Valid Input Test ---")

request = InsightRequest(**data)

print(request.model_dump())


print("\n--- Invalid Input Test ---")

data["current_stock"] = -5000

try:
    request = InsightRequest(**data)

except ValidationError as error:
    print(error)
