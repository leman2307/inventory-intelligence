
# Inventory Intelligence API

An adaptive machine learning and inventory intelligence service for restaurant ERP systems, built with Python, FastAPI, and scikit-learn.

**Version: 3.1.0**

## Overview

Inventory Intelligence integrates with a Java Spring Boot restaurant ERP through REST APIs to transform historical ingredient consumption into actionable inventory insights.

The service operates independently without modifying the ERP source code or accessing its database directly.

It dynamically selects forecasting methods according to historical data availability and model performance, providing business-specific demand forecasts, stock depletion estimates, unusual consumption detection, and purchase recommendations.

## Key Features

- JWT-based authentication and authorization through the ERP backend
- Business-specific and inventory-specific demand forecasting
- Adaptive forecasting based on historical data availability
- Automatic preprocessing of historical consumption
- Zero-filling of days without sales
- Exclusion of stockout days and incomplete training days
- Bounded historical data retrieval
- Linear Regression and Random Forest model selection
- Chronological backtesting using Mean Absolute Error
- Comparison against historical average and weekday baselines
- Daily model caching with history-change detection
- Per-item cache locking
- Bounded concurrent model training
- Statistical unusual consumption detection
- Stock depletion estimation
- Purchase recommendations with safety margins and supplier lead time
- Configurable ERP request timeout
- Development-only demonstration endpoints
- REST API with interactive Swagger documentation
- Docker support with configurable runtime port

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

The intelligence service forwards the authenticated user's JWT to the ERP backend.

Business and inventory access permissions are enforced by the ERP.

The intelligence service does not maintain a separate authentication database, use shared ERP credentials, or access PostgreSQL directly.

## Adaptive Forecasting Strategy

| Valid historical days | Forecasting method |
|---|---|
| 0–6 | Insufficient data (`none`) |
| 7–20 | Historical average (`average`) |
| 21–59 | Weekday average (`weekday`) |
| 60+ | Best-performing ML model or statistical baseline |

For inventory items with at least 60 valid historical days, the service evaluates four forecasting methods:

- Historical Average
- Weekday Average
- Linear Regression
- Random Forest Regressor

The methods are compared using chronological backtesting and Mean Absolute Error (MAE).

A machine learning model is selected only when its MAE is strictly lower than both statistical baselines.

Otherwise, the statistical baseline with the lowest MAE is selected.

When an ML model and the best baseline achieve equal MAE, the baseline is preferred.

This strategy avoids unnecessary model complexity when simpler forecasting methods perform equally well or better.

## Machine Learning

### Candidate Models

- Linear Regression
- Random Forest Regressor

### Live Forecasting Features

- Day index
- Day of week
- Weekend indicator
- Cyclical weekday sine encoding
- Cyclical weekday cosine encoding

Calendar-based features allow the live forecasting pipeline to operate on historical data containing gaps caused by excluded stockout days.

### Training Strategy

Models are trained dynamically for individual inventory items.

Chronological backtesting preserves the temporal ordering of historical observations.

The selected ML model is refitted using all available valid historical observations before generating future predictions.

Random Forest uses single-job execution (`n_jobs=1`) to reduce resource contention during concurrent training.

Real inventory models are not committed to the repository.

The repository includes a separate synthetic demonstration model for development purposes.

## Data Preprocessing

The preprocessing pipeline:

1. Retrieves business metadata and inventory information from the ERP.
2. Determines the current date using the business timezone.
3. Retrieves historical consumption using the inventory tracking date.
4. Limits ERP consumption requests to a maximum of 366 inclusive calendar days.
5. Excludes incomplete initial tracking days.
6. Fills missing sales days with zero consumption.
7. Removes stockout days.
8. Excludes the current day from model training.
9. Validates and chronologically orders historical observations.

### Historical Data Limit

The maximum ERP request interval is 366 inclusive calendar days, including the current business-local date.

Since the current day is excluded from training, a maximum of 365 completed calendar days is available for historical analysis.

The actual number of valid training observations may be lower because of:

- Recent inventory creation
- Incomplete initial tracking days
- Stockout days

Older historical observations are not retrieved or used by the current implementation.

### Consumption Definition

Historical consumption is obtained from the ERP consumption reporting endpoint.

The current ERP reporting implementation includes sales-related ingredient consumption.

Waste and manual inventory adjustments are not included in the demand forecasting history.

## Model Evaluation

The following results were obtained using development-only simulated ERP sales data with 82 valid historical days.

| Forecasting method | MAE (ml) |
|---|---:|
| Historical Average | 598.26 |
| Weekday Average | 300.32 |
| Linear Regression | 292.90 |
| Random Forest | 226.78 |

Random Forest achieved approximately:

- 62.09% lower MAE than the historical average baseline.
- 24.49% lower MAE than the weekday average baseline.

These results were obtained during model-selection backtesting on simulated ERP sales.

They do not represent independent validation on real restaurant data or a guaranteed forecasting accuracy.

## Model Caching

Forecasting bundles are cached in memory using the following composite key:

```text
(business_id, inventory_id)
```

Each cache entry contains:

- Training date
- Historical data signature
- Selected forecasting method
- Trained model, when applicable
- Model evaluation scores

### Cache Invalidation

Cache entries are refreshed when:

- The business-local analysis date changes.
- Historical consumption data changes.
- A previously cached entry has been evicted.
- The service restarts.

Historical data changes are detected using a SHA-256 signature generated from normalized consumption history.

### Cache Capacity

The cache uses a Least Recently Used (LRU) eviction strategy.

Maximum cache capacity:

```text
128 entries per process
```

When the cache reaches its capacity, the least recently used entry is removed.

### Concurrent Request Handling

The cache uses per-item locking to prevent duplicate concurrent training for the same business and inventory item.

A short-lived global lock protects shared cache metadata.

Model training is performed outside the global cache lock, allowing unrelated cache requests to continue.

A bounded semaphore limits simultaneous model training operations:

```text
Maximum concurrent training operations: 2 per process
```

Unused item locks are automatically removed.

Cache generation tracking prevents an in-progress training operation from repopulating the cache after it has been explicitly cleared.

### Development Benchmark

In an earlier development benchmark, forecasting execution time decreased from approximately 3.40 seconds to 0.053 seconds after caching.

This represents approximately a 98.4% reduction in forecasting execution time for that specific experiment.

The benchmark measures the forecasting function rather than complete HTTP request latency.

It is not a production load test or a benchmark of the V3.1 concurrency improvements.

## Inventory Intelligence

### Stock Depletion

Estimated stock depletion is calculated using cumulative predicted daily consumption.

The result is expressed in days and may contain a fractional value.

If the inventory is not expected to run out within the forecast horizon, the service returns `null`.

If current stock is zero, the service returns zero days remaining.

### Unusual Consumption

The latest completed valid consumption day is compared with earlier valid historical observations.

Consumption is flagged as unusual when it exceeds the historical mean by more than two standard deviations.

```text
Unusual consumption threshold =
    Historical mean + 2 × Historical standard deviation
```

At least seven earlier valid observations are required for comparison.

The current incomplete day and stockout days are excluded from this analysis.

This means unusual consumption does not necessarily describe today's consumption or yesterday's consumption if yesterday was a stockout day.

The method detects unusually high consumption rather than all possible anomaly types.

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

The recommendation accounts for:

- Predicted consumption
- Target inventory coverage
- Supplier lead time
- Historical demand variability
- Minimum stock threshold
- Current available stock

The safety margin is a statistical heuristic, not a guaranteed service level.

Purchase recommendations may contain fractional quantities.

For indivisible inventory units such as `pcs`, the frontend should round positive purchase recommendations upward when displaying actionable purchase quantities.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| FastAPI | REST API |
| Uvicorn | ASGI server |
| scikit-learn | Machine learning |
| Pandas | Data preprocessing |
| NumPy | Numerical calculations |
| Pydantic | Request validation |
| Requests | ERP communication |
| python-dotenv | Environment configuration |
| Pytest | Automated testing |
| Docker | Containerization |

## Local Installation

### Prerequisites

- Python 3.13
- Git
- A running Java Spring Boot ERP backend
- Docker Desktop, if using containers

### Clone the Repository

The V3.1 implementation is maintained on the feature branch.

```bash
git clone -b feature/live-inventory-intelligence https://github.com/leman2307/inventory-intelligence.git
cd inventory-intelligence
```

### Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment using Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Or using Windows Command Prompt:

```cmd
venv\Scripts\activate.bat
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file using `.env.example` as a reference.

Example local development configuration:

```env
ERP_BASE_URL=http://localhost:8080
ERP_TIMEOUT=90
ENABLE_DEMO_ENDPOINTS=true
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| ERP_BASE_URL | http://localhost:8080 | Java ERP backend URL |
| ERP_TIMEOUT | 90 | ERP HTTP request timeout in seconds |
| ENABLE_DEMO_ENDPOINTS | false | Enables development demonstration endpoints |
| PORT | 8000 | Docker runtime listening port |

`ERP_TIMEOUT` configures the Requests HTTP timeout. It is not a guaranteed maximum duration for an entire intelligence request.

`PORT` is used by the Docker container startup command.

Demo endpoints are disabled by default and should remain disabled in production environments.

The `.env` file must not be committed to version control.

### Start the API

```bash
python -m uvicorn main:app --reload --port 8000
```

The Java ERP backend must be running separately.

## Docker

### Build the Image

```bash
docker build -t inventory-intelligence:3.1 .
```

### Run with Docker Desktop

```bash
docker run --rm --name inventory-intelligence -p 127.0.0.1:8000:8000 -e ERP_BASE_URL=http://host.docker.internal:8080 -e ERP_TIMEOUT=90 -e ENABLE_DEMO_ENDPOINTS=false inventory-intelligence:3.1
```

The ERP backend must be accessible from the container.

`host.docker.internal` is used to access the host machine when running Docker Desktop.

For other deployment environments, configure `ERP_BASE_URL` according to the actual network architecture.

### Custom Runtime Port

The Docker container supports a configurable runtime port.

Example:

```bash
docker run --rm --name inventory-intelligence -p 127.0.0.1:9000:9000 -e PORT=9000 -e ERP_BASE_URL=http://host.docker.internal:8080 inventory-intelligence:3.1
```

Health endpoint:

```text
http://localhost:9000/health
```

### Development Demo Mode

To enable demonstration endpoints inside Docker, explicitly provide:

```text
-e ENABLE_DEMO_ENDPOINTS=true
```

Do not enable demonstration endpoints in production deployments.

## API Documentation

Swagger UI:

http://localhost:8000/docs

| Method | Endpoint | Description |
|---|---|---|
| GET | / | API version |
| GET | /health | Service health |
| POST | /insights | Development-only rule-based inventory analysis |
| POST | /intelligence/demo | Development-only synthetic ML demonstration |
| GET | /businesses/{businessId}/items/{inventoryId}/intelligence | Authenticated ERP intelligence |

The `/health` endpoint indicates that the intelligence service is running. It does not independently verify ERP availability.

### Live Intelligence Endpoint

```http
GET /businesses/{businessId}/items/{inventoryId}/intelligence?target_days=7&lead_days=1
```

Required request header:

```http
Authorization: Bearer <ERP_ACCESS_TOKEN>
```

### Request Parameters

| Parameter | Default | Valid range |
|---|---:|---|
| businessId | Required | Positive integer |
| inventoryId | Required | Positive integer |
| target_days | 7 | 1–90 |
| lead_days | 1 | 0–30 |

### Example Response

The following is an illustrative response:

```json
{
  "method": "average",
  "history_days": 10,
  "unit": "ml",
  "daily_forecast": [
    {
      "date": "2026-12-15",
      "quantity": 1000.0
    },
    {
      "date": "2026-12-16",
      "quantity": 1000.0
    },
    {
      "date": "2026-12-17",
      "quantity": 1000.0
    }
  ],
  "days_left": 2.5,
  "unusual_use": {
    "is_unusual": false,
    "percent": 0.0
  },
  "suggested_purchase": 5500.0
}
```

This example assumes `target_days=2` and `lead_days=1`.

### Forecasting Method Values

| Value | Description |
|---|---|
| none | Insufficient historical data |
| average | Historical average forecasting |
| weekday | Weekday-based forecasting |
| model | Machine learning forecasting |

### Error Handling

| HTTP status | Description |
|---:|---|
| 401 | Missing, invalid, or expired authentication |
| 403 | Insufficient ERP access permissions |
| 404 | Resource not found or demonstration endpoint disabled |
| 422 | Invalid request parameters |
| 500 | Internal intelligence service error |
| 502 | Unexpected ERP response or upstream HTTP error |
| 503 | ERP backend unavailable |
| 504 | ERP request timeout |

The live endpoint forwards the user's JWT to the ERP backend.

ERP authentication and authorization errors are propagated to the client using the corresponding HTTP status codes.

## Security

- Live intelligence requests require an ERP-issued JWT.
- Business and inventory permissions are enforced by the ERP backend.
- Cache entries are isolated using business and inventory identifiers.
- ERP access is checked before live forecasting results are generated.
- Shared ERP service credentials are not required.
- Legacy API-key authentication is not supported.
- Demonstration endpoints are disabled by default.
- Sensitive environment configuration is excluded from version control.

Production deployments should additionally configure HTTPS, network access controls, request limits, and appropriate infrastructure-level security.

## Frontend Integration

The React Native application communicates directly with the Inventory Intelligence API using the authenticated user's ERP access token.

The frontend is responsible for:

- Providing the JWT in the Authorization header
- Handling authentication and authorization errors
- Displaying localized messages
- Interpreting nullable response fields
- Displaying forecast quantities and inventory units
- Rounding purchase quantities upward for indivisible units where appropriate

See [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) for integration details.

## Testing

Run the automated test suite:

```bash
python -m pytest -q
```

Run tests with concise error reporting:

```bash
python -m pytest -q --tb=short
```

### Automated Test Coverage

The test suite includes 159 automated test cases covering:

- Rule-based inventory intelligence
- Request validation
- Historical data preprocessing
- Stockout exclusion
- Incomplete training day exclusion
- Adaptive forecasting thresholds
- ML model selection and statistical fallback
- Comparison against both forecasting baselines
- Model-selection tie handling
- Business and inventory cache isolation
- Cache invalidation
- Concurrent cache requests
- Duplicate training prevention
- Cache lock cleanup after training errors
- Cache clearing during training
- JWT forwarding
- ERP error handling
- Configurable ERP timeout
- Production demonstration endpoint protection
- Historical request interval limits

### Environment Independence

Automated tests explicitly configure demonstration endpoint behavior where required.

The test suite is designed to run without a local `.env` file and without a running ERP backend.

External ERP requests are mocked in automated unit and API tests.

### Integration Validation

Previous development integration tests validated:

- Dockerized communication with the Java ERP backend
- Authenticated live intelligence requests
- ERP-based authorization behavior
- Adaptive forecasting using simulated ERP sales

V3.1 additionally supports a configurable Docker runtime port.

Automated tests do not replace production load testing or independent real-world forecasting evaluation.

## Current Limitations

- Real-world forecasting performance requires validation using actual restaurant sales.
- Model-selection backtesting is not an independent test of future forecasting accuracy.
- Historical retrieval is limited to 366 inclusive calendar days.
- The model cache is process-local and non-persistent.
- Cache capacity and concurrent training limits apply separately to each process.
- Concurrent training limits have not been tuned through production load testing.
- Stockout days are excluded rather than reconstructed.
- Waste and manual inventory adjustments are excluded from consumption forecasting.
- Forecasting starts from the current business-local date and may conservatively include demand already consumed today.
- Unusual consumption detection evaluates the latest completed valid day rather than real-time consumption.
- ERP request timeouts do not guarantee an end-to-end response deadline.
- Safety margin calculations rely on simplified statistical assumptions.
- A known Starlette TestClient dependency deprecation warning may appear during automated testing.
- The service is designed as a university project MVP rather than a fully hardened production deployment.

## Version History

### V3.1.0

- Fixed historical request intervals exceeding the ERP date range limit.
- Added configurable ERP HTTP timeout.
- Improved model selection using both historical average and weekday baselines.
- Added statistical baseline selection when ML models do not improve MAE.
- Reduced Random Forest parallel resource usage.
- Replaced global training serialization with per-item cache locking.
- Added bounded concurrent model training.
- Improved cache invalidation safety.
- Disabled demonstration endpoints by default.
- Added configurable Docker runtime port.
- Updated deprecated Pandas weekday attributes.
- Added security, concurrency, and regression tests.
- Improved test independence from local environment configuration.

### V3.0.0

- JWT-based ERP integration.
- Business-specific and inventory-specific live intelligence.
- Adaptive forecasting based on historical data availability.
- Dynamic ML training and model caching.
- Business-timezone-aware preprocessing.
- Statistical unusual consumption detection.
- Lead-time-aware purchase recommendations.

### V2.0

- Synthetic consumption forecasting.
- Machine learning model evaluation.
- Rule-based inventory intelligence.
- REST API and Docker integration.

## Related Project

Java Spring Boot ERP:

https://github.com/fidan-ali/smart-inventory-management-system

## Author

Laman Alizade

AI/ML development, forecasting, inventory intelligence, API integration, and testing.

## License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.
