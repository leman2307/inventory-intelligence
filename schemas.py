
from pydantic import BaseModel, Field, FiniteFloat
from typing import Annotated


NonNegativeNumber = Annotated[
    FiniteFloat, Field(ge=0)
]


class InsightRequest(BaseModel):
    product_name: str = Field(min_length=1)

    current_stock: NonNegativeNumber

    minimum_threshold: NonNegativeNumber

    history: list[NonNegativeNumber]

    today_consumption: NonNegativeNumber

    unit: str = Field(min_length=1)

    target_days: int = Field(default=7, ge=1, le=365)

    anomaly_threshold: NonNegativeNumber = 20
class DemoIntelligenceRequest(BaseModel):

    current_stock: NonNegativeNumber = 28000

    minimum_threshold: NonNegativeNumber = 5000

    forecast_days: int = Field(
        default=7,
        ge=1,
        le=30
    )