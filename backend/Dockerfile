FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY database.py schemas.py auth.py admin_config.py migrations.py property_permissions.py neighborhoods.py main.py etl_pipeline.py ml_model.py benchmark_performance.py ./
COPY tests ./tests
COPY pytest.ini schema.sql data.csv ./

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
