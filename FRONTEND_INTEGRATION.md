
# Frontend Integration Guide

## 1. Overview

Inventory Intelligence is an independent Python FastAPI
microservice that extends the restaurant ERP with:

- Stock depletion prediction
- Low-stock alerts
- Consumption anomaly detection
- Purchase recommendations
- Machine learning demand forecasting
- Daily stock projections

The service communicates with the existing Java ERP
through REST APIs.

No Java source code or database changes are required.

## 2. Service URLs

Java ERP:
http://localhost:8080

Inventory Intelligence:
http://localhost:8000

Swagger documentation:
http://localhost:8000/docs

## 3. Available Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health check |
| POST | /insights | Rule-based intelligence |
| POST | /intelligence/demo | Synthetic ML demonstration |
| GET | /intelligence/live | Real ERP inventory insights |

## 4. Demo Intelligence

Endpoint:

POST /intelligence/demo

Request body:

```json
{
  "current_stock": 28000,
  "minimum_threshold": 5000,
  "forecast_days": 7
}
```

Response sections:

- rule_based_insights
- ml_forecast
- ml_inventory_insights

The frontend can display:

- Current inventory quantity
- Average daily consumption
- Estimated depletion date
- Recommended purchase quantity
- Seven-day demand forecast
- Daily stock projection
- Inventory risk level

All demo results must be labelled as synthetic.

## 5. Live Intelligence

Endpoint:

GET /intelligence/live?business_id=2&inventory_id=2

Required header:

X-API-Key: YOUR_INTELLIGENCE_API_KEY

The service retrieves actual inventory and consumption
information from the Java ERP.

The business and inventory IDs must correspond to
resources accessible by the configured ERP account.

Live predictive recommendations are currently disabled
until verified historical data is available.

## 6. Suggested Status Colors

| Status | Color |
|---|---|
| HEALTHY | Green |
| WARNING | Orange |
| CRITICAL | Red |
| OUT_OF_STOCK | Dark red |
| UNKNOWN | Gray |

## 7. Error Handling

| Status code | Meaning |
|---|---|
| 200 | Successful request |
| 401 | Invalid or missing API key |
| 403 | ERP access denied |
| 404 | Resource not found |
| 422 | Invalid request data |
| 500 | Internal intelligence error |
| 502 | ERP request failed |
| 503 | Service unavailable |
| 504 | ERP request timed out |

## 8. Security

Never expose the intelligence API key or ERP credentials
in frontend JavaScript.

Protected live requests must pass through a trusted
server-side proxy.

The current implementation uses a configured ERP
service account and is intended for local demonstration.

Production deployment requires per-user authentication,
business-level authorization and secure secret management.

Browser requests from a different origin require
a same-origin proxy or an explicitly configured CORS policy.

## 9. Current Limitations

- ML models are trained on synthetic milk consumption.
- Live ML forecasting is not enabled.
- Real historical data is required for production validation.
- Purchase recommendations do not consider supplier lead times.
- Forecasts do not account for incoming purchase orders.
- Forecast accuracy is not guaranteed on real restaurant data.
