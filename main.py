
import os
import secrets
import logging
import requests

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Query
)

from fastapi.security import APIKeyHeader

from schemas import (
    InsightRequest,
    DemoIntelligenceRequest
)

from rules import generate_insights

from intelligence import (
    generate_demo_intelligence,
    generate_live_intelligence
)


load_dotenv()

logger = logging.getLogger(__name__)


app = FastAPI(
    title="Inventory Intelligence API",
    description=(
        "Rule-based inventory intelligence "
        "and ML demand forecasting "
        "for restaurant ERP systems"
    ),
    version="2.0.0"
)


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(
    api_key: str | None = Depends(api_key_header)
):

    expected_key = os.getenv(
        "INTELLIGENCE_API_KEY"
    )

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Live intelligence is not configured"
        )

    if not api_key or not secrets.compare_digest(
        api_key,
        expected_key
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )


@app.get("/")
def root():

    return {
        "message": "Inventory Intelligence API",
        "version": "2.0.0"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "inventory-intelligence"
    }


@app.post("/insights")
def create_insights(request: InsightRequest):

    return generate_insights(
        **request.model_dump()
    )


@app.post("/intelligence/demo")
def demo_intelligence(
    request: DemoIntelligenceRequest
):

    try:

        return generate_demo_intelligence(
            **request.model_dump()
        )

    except Exception:

        logger.exception(
            "Demo intelligence generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate demo intelligence"
        )


@app.get(
    "/intelligence/live",
    dependencies=[Depends(verify_api_key)]
)
def live_intelligence(
    business_id: int = Query(gt=0),
    inventory_id: int = Query(gt=0)
):

    try:

        return generate_live_intelligence(
            business_id,
            inventory_id
        )

    except requests.Timeout:

        raise HTTPException(
            status_code=504,
            detail="ERP service timed out"
        )

    except requests.ConnectionError:

        raise HTTPException(
            status_code=503,
            detail="ERP service is unavailable"
        )

    except requests.HTTPError as error:

        status = (
            error.response.status_code
            if error.response is not None
            else 502
        )

        if status in [403, 404]:

            raise HTTPException(
                status_code=status,
                detail="ERP resource unavailable or access denied"
            )

        raise HTTPException(
            status_code=502,
            detail="ERP request failed"
        )

    except Exception:

        logger.exception(
            "Live intelligence generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate live intelligence"
        )
