"""Celery application factory."""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "autocloud",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_soft_time_limit=3600,
    task_time_limit=7200,
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["app.workers"])
