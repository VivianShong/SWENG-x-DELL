FROM python:3.12-slim

WORKDIR /engine

COPY python_requirements.txt .
RUN pip install --no-cache-dir -r python_requirements.txt

COPY . .

CMD ["python", "main.py"]
