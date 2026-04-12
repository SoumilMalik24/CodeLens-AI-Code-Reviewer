import os
import sys

# Ensure the backend root directory is in sys.path so modules like `models` are discoverable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from celery import Celery
from core.config import settings

celery_app = Celery(
    "code_reviewer",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["services.tasks"]
)   

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    task_track_started = True,
    result_expires=3600,
)