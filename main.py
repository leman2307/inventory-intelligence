
import os
import logging
import requests

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Query,
    Path
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from schemas import (
    InsightRequest,
    DemoIntelligenceRequest
)

from rules import generate_insights

from intelligence import (
    generate_demo_intelligence,
    generate_item_intelligence
)


load_dotenv()

logger = logging.getLogger(__name__)


ENABLE_DEMO_ENDPOINTS = (
    os.getenv("ENABLE_DEMO_ENDPOINTS", "false")
    .strip()
    .lower() == "true"
)


app = FastAPI(
    title="Inventory Intelligence API",
    description=(
        "Adaptive demand forecasting and "
        "inventory intelligence for restaurant ERP"
    ),
    version="3.1.0"
)


bearer_scheme = HTTPBearer(
    auto_error=False
)


def require_demo_enabled():

    if not ENABLE_DEMO_ENDPOINTS:

        raise HTTPException(
            status_code=404,
            detail="NOT_FOUND"
        )


def get_user_token(
    credentials: HTTPAuthorizationCredentials | None
    = Depends(bearer_scheme)
):

    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials.strip()
    ):

        raise HTTPException(
            status_code=401,
            detail="UNAUTHORIZED",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    return credentials.credentials


@app.get("/")
def root():

    return {
        "message": "Inventory Intelligence API",
        "version": "3.1.0"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "inventory-intelligence"
    }


@app.post(
    "/insights",
    dependencies=[Depends(require_demo_enabled)]
)
def insights(request: InsightRequest):

    return generate_insights(
        **request.model_dump()
    )


@app.post(
    "/intelligence/demo",
    dependencies=[Depends(require_demo_enabled)]
)
def demo_intelligence(request: DemoIntelligenceRequest):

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
            detail="DEMO_GENERATION_FAILED"
        )


@app.get(
    "/businesses/{businessId}/items/"
    "{inventoryId}/intelligence"
)
def item_intelligence(
    businessId: int = Path(gt=0),
    inventoryId: int = Path(gt=0),
    target_days: int = Query(
        default=7,
        ge=1,
        le=90
    ),
    lead_days: int = Query(
        default=1,
        ge=0,
        le=30
    ),
    token: str = Depends(get_user_token)
):

    try:

        return generate_item_intelligence(
            token=token,
            business_id=businessId,
            inventory_id=inventoryId,
            target_days=target_days,
            lead_days=lead_days
        )

    except requests.Timeout:

        raise HTTPException(
            status_code=504,
            detail="ERP_TIMEOUT"
        )

    except requests.ConnectionError:

        raise HTTPException(
            status_code=503,
            detail="ERP_UNAVAILABLE"
        )

    except requests.HTTPError as error:

        status = (
            error.response.status_code
            if error.response is not None
            else 502
        )

        if status == 401:

            raise HTTPException(
                status_code=401,
                detail="UNAUTHORIZED",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        if status == 403:

            raise HTTPException(
                status_code=403,
                detail="FORBIDDEN"
            )

        if status == 404:

            raise HTTPException(
                status_code=404,
                detail="NOT_FOUND"
            )

        raise HTTPException(
            status_code=502,
            detail="ERP_REQUEST_FAILED"
        )

    except Exception:

        logger.exception(
            "Item intelligence generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="INTELLIGENCE_GENERATION_FAILED"
        )
