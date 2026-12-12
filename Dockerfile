
FROM python:3.13.3-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY main.py .
COPY schemas.py .
COPY rules.py .
COPY erp_client.py .
COPY preprocessing.py .
COPY features.py .
COPY predict.py .
COPY ml_inventory.py .
COPY intelligence.py .

# Copy synthetic dataset
COPY data/synthetic_consumption.csv data/synthetic_consumption.csv

# Copy final trained ML model
COPY models/demo_model.joblib models/demo_model.joblib

# Expose FastAPI port
EXPOSE 8000

# Start the intelligence API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
