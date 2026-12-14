# Inventory Intelligence API

An adaptive machine learning and inventory intelligence service for restaurant ERP systems, built with Python, FastAPI, and scikit-learn.

**Version: 3.0.0**

## Overview

Inventory Intelligence integrates with a Java Spring Boot restaurant ERP through REST APIs to transform historical ingredient consumption into actionable inventory insights.

The service operates independently without modifying the ERP source code or accessing its database directly.

## Key Features

- JWT-based authentication and authorization through the ERP backend
- Business-specific and inventory-specific demand forecasting
- Adaptive forecasting based on historical data availability
- Automatic preprocessing of historical consumption
- Zero-filling of days without sales
- Exclusion of stockout days and incomplete training days
- Linear Regression and Random Forest model selection
- Chronological backtesting using Mean Absolute Error
- Daily model caching with history-change detection
- Statistical unusual consumption detection
- Stock depletion estimation
- Purchase recommendations with safety stock and supplier lead time
- REST API with interactive Swagger documentation
- Docker support

## System Architecture

```text
React Native Application
         |
         | JWT + REST API
         v
Inventory Intelligence API (FastAPI)
         |
         | Forwarded JWT + REST API
         v
Java Spring Boot ERP
         |
         v
PostgreSQL
```

The intelligence service forwards the authenticated user's JWT to the ERP backend. Business and inventory access permissions are enforced by the ERP.

## Adaptive Forecasting Strategy

| Valid historical days | Forecasting method |
|---|---|
| 0–6 | Insufficient data |
| 7–20 | Historical average |
| 21–59 | Weekday average |
| 60+ | ML model if it outperforms the historical average in backtesting |

When a machine learning model does not outperform the historical average, the service falls back to weekday-based forecasting.

## Machine Learning

Candidate models:

- Linear Regression
- Random Forest Regressor

Live forecasting features:

- Day index
- Day of week
- Weekend indicator
- Cyclical weekday sine encoding
- Cyclical weekday cosine encoding

Models are trained dynamically for individual inventory items. Real inventory models are not committed to the repository.

## Data Preprocessing

The preprocessing pipeline:

1. Retrieves inventory metadata and consumption history from the ERP.
2. Uses the business timezone and inventory tracking date.
3. Excludes incomplete initial tracking days.
4. Fills missing sales days with zero consumption.
5. Removes stockout days.
6. Excludes the current day from model training.

## Model Evaluation

The following results were obtained using development-only simulated ERP sales data with 82 valid historical days.

| Forecasting method | MAE (ml) |
|---|---:|
| Historical Average | 598.26 |
| Weekday Average | 300.32 |
| Linear Regression | 292.90 |
| Random Forest | 226.78 |

Random Forest achieved approximately 62.09% lower MAE than the historical average baseline in the model-selection backtest.

These results are based on simulated sales and are not independent validation on real restaurant data.

## Model Caching

Models are cached in memory using business ID and inventory ID.

Cache entries are refreshed when:

- The business-local analysis date changes.
- Historical consumption data changes.
- The service restarts or the cache entry is evicted.

In one development benchmark, forecasting execution time decreased from approximately 3.40 seconds to 0.053 seconds after caching.

## Inventory Intelligence

### Stock Depletion

Estimated stock depletion is calculated using cumulative predicted daily consumption.

If the inventory is not expected to run out within the forecast horizon, the service returns null.

### Unusual Consumption

The latest completed valid consumption day is compared with historical consumption.

Consumption is flagged as unusual when it exceeds the historical mean by more than two standard deviations.

### Purchase Recommendation

```text
Forecast horizon = Target days + Lead days

Safety margin = 1.65 × Daily standard deviation
                × sqrt(Forecast horizon)

Suggested purchase = max(
    0,
    Expected demand
    + Safety margin
    + Minimum stock
    - Current stock
)
```

The safety margin is a statistical heuristic, not a guaranteed service level.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| FastAPI | REST API |
| scikit-learn | Machine learning |
| Pandas | Data preprocessing |
| NumPy | Numerical calculations |
| Pydantic | Request validation |
| Requests | ERP communication |
| Pytest | Automated testing |
| Docker | Containerization |

## Local Installation

```bash
git clone https://github.com/leman2307/inventory-intelligence.git
cd inventory-intelligence

python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
ERP_BASE_URL=http://localhost:8080
```

Start the API:

```bash
uvicorn main:app --reload --port 8000
```

The Java ERP backend must be running separately.

## Docker

Build the image:

```bash
docker build -t inventory-intelligence:3.0 .
```

Run the container using Docker Desktop:

```bash
docker run --rm --name inventory-intelligence -p 127.0.0.1:8000:8000 -e ERP_BASE_URL=http://host.docker.internal:8080 inventory-intelligence:3.0
```

## API Documentation

Swagger UI: http://localhost:8000/docs

| Method | Endpoint | Description |
|---|---|---|
| GET | / | API version |
| GET | /health | Service health |
| POST | /insights | Rule-based inventory analysis |
| POST | /intelligence/demo | Synthetic ML demonstration |
| GET | /businesses/{businessId}/items/{inventoryId}/intelligence | Authenticated ERP intelligence |

The live intelligence endpoint requires a valid ERP-issued JWT.

## Testing

```bash
python -m pytest -q
```

Development validation:

- 122 automated tests passed.
- Dockerized service successfully communicated with the ERP backend.
- Authenticated intelligence requests returned HTTP 200.

## Current Limitations

- Real-world forecasting performance requires validation using actual restaurant sales.
- The model cache is process-local and non-persistent.
- Stockout days are excluded rather than reconstructed.
- Forecasting starts from the current business-local date and may conservatively include demand already consumed today.
- The service is designed as a university project MVP rather than a production deployment.

## Related Project

Java Spring Boot ERP:

https://github.com/fidan-ali/smart-inventory-management-system

## Author

Laman Alizade

AI/ML development, forecasting, inventory intelligence, API integration, and testing.
## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
## Testing

- 136 automated tests passed.
- Adaptive forecasting thresholds validated.
- ML model selection and fallback tested.
- Model cache isolation and invalidation tested.
- Docker integration successfully validated.
- Cross-business authorization validated.