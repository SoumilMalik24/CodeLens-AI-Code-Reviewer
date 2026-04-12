#!/bin/bash

# Start Celery worker in the background
echo "Starting Celery worker..."
celery -A core.celery_app worker --loglevel=info --pool=solo &

# Start FastAPI server
echo "Starting FastAPI server..."
uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
