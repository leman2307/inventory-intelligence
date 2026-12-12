
from fastapi import FastAPI

from schemas import InsightRequest
from rules import generate_insights


app = FastAPI(
    title="Inventory Intelligence API",
    description="Intelligent inventory analysis for restaurant ERP systems",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Inventory Intelligence API",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "inventory-intelligence"
    }


@app.post("/insights")
def create_insights(request: InsightRequest):
    insights = generate_insights(
        **request.model_dump()
    )

    return insights
