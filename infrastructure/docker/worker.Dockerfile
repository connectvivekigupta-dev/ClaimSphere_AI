FROM python:3.11-slim

WORKDIR /app
COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN pip install --no-cache-dir -e /app/backend

COPY backend /app/backend
COPY worker /app/worker

ENV PYTHONPATH=/app
CMD ["celery", "-A", "worker.celery_app:celery_app", "worker", "--loglevel=info"]
