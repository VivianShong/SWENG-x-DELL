FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY ./requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY ./ingestion /app/ingestion
COPY ./common /app/common

# Set Python path
ENV PYTHONPATH=/app

# Expose port (if needed for health checks)
EXPOSE 8000

# Run the ingestion service
CMD ["python", "-m", "ingestion.main"]