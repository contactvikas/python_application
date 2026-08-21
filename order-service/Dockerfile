# order-service Dockerfile (orchestrator - product-service & payment-service ni call chestundi)

FROM python:3.11-slim

WORKDIR /app

# psycopg2 ki system level libpq-dev kavali
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first -> Docker layer caching valla, requirements.txt
# maaraninnappudu matrame pip install malli avutundi (faster rebuilds)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Ippudu app code copy cheyandi
COPY app/ ./app/

EXPOSE 8003

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
