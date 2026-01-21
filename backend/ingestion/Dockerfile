# Ingestion Service Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY common/ ./common/
COPY ingestion/ ./ingestion/

# TODO: Add your ingestion entry point
# CMD ["python", "ingestion/consumer.py"]
