"""app/workers/celery_app.py — Celery application configuration"""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "cloudplatform",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer=settings.CELERY_TASK_SERIALIZER,
    result_serializer=settings.CELERY_RESULT_SERIALIZER,
    accept_content=settings.CELERY_ACCEPT_CONTENT,
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    task_acks_late=True,
    worker_prefetch_multiplier=1,  # One task per worker — prevents pile-up
    task_reject_on_worker_lost=True,
    result_expires=86400,  # Results expire after 24h
    # Security
    task_always_eager=False,
    broker_transport_options={"visibility_timeout": 3600},
    broker_connection_retry_on_startup=True,
    # Queues
    task_routes={
        "tasks.provision_landing_zone": {"queue": "provisioning"},
        "tasks.run_drift_detection": {"queue": "compliance"},
        "tasks.run_compliance_assessment": {"queue": "compliance"},
        "tasks.build_golden_image": {"queue": "image_builds"},
        "tasks.sync_itsm_changes": {"queue": "integrations"},
    },
    # Periodic tasks (beat schedule)
    beat_schedule={
        "drift-detection-hourly": {
            "task": "tasks.run_drift_detection_all",
            "schedule": crontab(minute=0),  # Every hour
        },
        "compliance-assessment-daily": {
            "task": "tasks.run_compliance_assessment_all",
            "schedule": crontab(hour=2, minute=0),  # 02:00 UTC
        },
        "itsm-sync": {
            "task": "tasks.sync_itsm_changes",
            "schedule": 30.0,  # Every 30 seconds
        },
        "image-patch-check-weekly": {
            "task": "tasks.check_image_patch_status",
            "schedule": crontab(day_of_week=1, hour=6, minute=0),  # Monday 06:00
        },
    },
)
