FROM python:3.12-slim

WORKDIR /engine


COPY python_requirements.txt .
RUN pip install --no-cache-dir -r python_requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

