
# Inventory Intelligence

An independent inventory intelligence microservice for
restaurant ERP systems, combining rule-based analytics
and machine learning demand forecasting.

The service integrates with an existing Java Spring Boot
ERP through REST APIs without modifying its source code
or accessing its database directly.

## Features

### Rule-Based Intelligence

- Average daily consumption calculation
- Stock depletion prediction
- Consumption anomaly detection
- Low-stock risk classification
- Automated purchase recommendations

### Machine Learning

- Synthetic consumption data generation
- Exploratory data analysis
- Time-series feature engineering
- Demand forecasting using Linear Regression
- Random Forest model comparison
- Moving Average baseline
- Recursive seven-day forecasting
- Multi-step backtesting
- Daily inventory projections

### Engineering

- REST API integration
- FastAPI and Pydantic validation
- API key authentication
- Automated unit and integration tests
- Dockerized deployment
- Environment-based configuration
- Interactive Swagger documentation

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.13 |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Visualization | Matplotlib, Seaborn |
| API | FastAPI, Uvicorn |
| Validation | Pydantic |
| Integration | Requests, REST API |
| Testing | Pytest, Pytest-cov |
| Model Serialization | Joblib |
| Deployment | Docker |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Restaurant Frontend]
    B[Java Spring Boot ERP]
    C[Python FastAPI Intelligence]
    D[PostgreSQL]
    E[Rule-Based Engine]
    F[ML Forecasting Engine]
    G[Trained Model]
    H[Data Preprocessing]

    A --> B
    A -. Server-side integration .-> C
    B --> D
    C -->|REST API| B
    C --> H
    H --> E
    C --> F
    F --> G
```

The Python service operates independently of the Java ERP.

## Machine Learning Methodology

### Dataset

A synthetic dataset containing 365 days of milk
consumption was generated to simulate restaurant demand.

The simulation includes:

- Weekly seasonality
- Increased weekend demand
- Gradual demand growth
- Random consumption variation
- Occasional demand spikes

### Feature Engineering

Nine time-series features are used:

1. Day of week
2. Weekend indicator
3. Day index
4. Lag 1
5. Lag 7
6. Lag 14
7. Rolling mean 7
8. Rolling mean 14
9. Rolling standard deviation 7

Lag and rolling features use previous observations
to prevent future target leakage.

### Evaluation Strategy

- Original observations: 365
- Usable observations after feature engineering: 351
- Training observations: 280
- Evaluation observations: 71
- Chronological 80/20 split
- Seven-day recursive backtesting
- 10 non-overlapping evaluation windows

### Seven-Day Model Performance

| Model | MAE (ml) | RMSE (ml) | MAPE | R2 |
|---|---:|---:|---:|---:|
| Linear Regression | 734.23 | 1028.38 | 6.73% | 0.5010 |
| Random Forest | 957.43 | 1243.35 | 8.88% | 0.2706 |
| Moving Average | 1168.36 | 1509.63 | 10.68% | -0.0753 |

Linear Regression achieved approximately 37.16%
lower MAE than the Moving Average baseline.

It was selected for the final demonstration model.

### Model Versioning

- V1.0: Initial forecasting implementation
- V2.0: Improved feature engineering and date handling
- V2.1: Final demonstration model refitted on all
  351 usable synthetic observations

The evaluation models are preserved separately from
the refitted demonstration model.

Reported evaluation metrics belong to V2.0.
V2.1 has not been independently evaluated.

## Project Structure

```text
inventory-intelligence/
├── data/
│   ├── synthetic_consumption.csv
│   └── featured_consumption.csv
├── models/
│   ├── best_model.joblib
│   ├── demo_model.joblib
│   ├── linear_regression.joblib
│   └── random_forest.joblib
├── reports/
│   └── figures/
├── main.py
├── schemas.py
├── rules.py
├── erp_client.py
├── preprocessing.py
├── generate_data.py
├── eda.py
├── features.py
├── forecasting.py
├── evaluate.py
├── predict.py
├── finalize_model.py
├── ml_inventory.py
├── intelligence.py
├── test_rules.py
├── test_api.py
├── test_preprocessing.py
├── test_predict.py
├── test_ml_inventory.py
├── test_intelligence.py
├── test_hybrid_api.py
├── test_erp_client.py
├── Dockerfile
├── .dockerignore
├── .gitignore
├── .env.example
├── requirements.txt
├── FRONTEND_INTEGRATION.md
└── README.md
```

## Local Installation

Clone the repository and navigate to its directory.

Create a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Create the environment configuration:

```powershell
Copy-Item .env.example .env
```

Configure ERP credentials and generate a secure API key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Store the generated key in INTELLIGENCE_API_KEY
inside the .env file.

Start the application:

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

Swagger UI:

http://localhost:8000/docs

## Docker Deployment

Build the Docker image:

```powershell
docker build -t inventory-intelligence:2.0 .
```

Run the container on Docker Desktop:

```powershell
docker run --rm --name inventory-intelligence -p 127.0.0.1:8000:8000 --env-file .env -e ERP_BASE_URL=http://host.docker.internal:8080 inventory-intelligence:2.0
```

The Java ERP must be running for live integration.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | API information |
| GET | /health | Service health check |
| POST | /insights | Rule-based inventory analytics |
| POST | /intelligence/demo | Synthetic ML intelligence |
| GET | /intelligence/live | Live ERP inventory insights |

### Demo Request

POST /intelligence/demo

```json
{
  "current_stock": 28000,
  "minimum_threshold": 5000,
  "forecast_days": 7
}
```

The response contains:

- Rule-based inventory insights
- Daily demand forecasts
- Total predicted demand
- Stock depletion estimates
- Inventory risk classification
- Purchase recommendations
- Daily stock projections

### Live Request

GET /intelligence/live?business_id=2&inventory_id=2

Required header:

X-API-Key: YOUR_INTELLIGENCE_API_KEY

Business and inventory IDs must correspond to
resources accessible by the configured ERP account.

## Testing

Run the automated test suite:

```powershell
python -m pytest -v
```

Generate a coverage report:

```powershell
python -m pytest --cov=rules --cov=schemas --cov=preprocessing --cov=predict --cov=ml_inventory --cov=intelligence --cov=main --cov=erp_client --cov-report=term-missing --cov-report=html
```

Previously measured coverage: 86% across the selected
application modules.

Tests cover:

- Rule-based calculations
- Input validation
- Data preprocessing
- Forecast generation
- Inventory recommendations
- API authentication
- ERP communication
- Exception handling
- Hybrid intelligence integration

## Reproduce the ML Pipeline

```powershell
python generate_data.py
python eda.py
python features.py
python forecasting.py
python evaluate.py
python finalize_model.py
python predict.py
```

## Security

- Credentials are stored in environment variables.
- Sensitive files are excluded from Git and Docker builds.
- Live intelligence endpoints require API key authentication.
- ERP communication uses authenticated REST requests.
- Protected requests must use a trusted server-side proxy.

## Current Limitations

- Machine learning models use synthetic milk consumption.
- Live predictive recommendations are disabled until
  verified historical ERP data is available.
- Model selection reused the evaluation period.
- Independent real-world validation is required.
- Purchase recommendations do not include supplier
  lead times or incoming orders.
- Seven-day forecasts have been backtested; longer
  forecast horizons have not been validated.
- The service uses a configured ERP account and is
  not yet a production multi-tenant solution.

## Future Improvements

- Training with real restaurant consumption data
- Multi-product demand forecasting
- Per-user ERP authentication
- Business-level authorization
- Automated model retraining
- Forecast uncertainty estimation
- Supplier lead-time optimization
- Frontend intelligence dashboard
- LLM-powered inventory assistant

## Related Project

Java Restaurant ERP:

https://github.com/fidan-ali/smart-inventory-management-system

## Author

Laman Alizada

AI Engineering | Machine Learning | Python Development
