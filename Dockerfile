
FROM python:3.13.3-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY schemas.py .
COPY rules.py .
COPY erp_client.py .
COPY preprocessing.py .
COPY features.py .
COPY predict.py .
COPY ml_inventory.py .
COPY intelligence.py .

COPY adaptive_forecasting.py .
COPY live_forecasting.py .
COPY model_cache.py .

COPY data/synthetic_consumption.csv data/
COPY models/demo_model.joblib models/

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
