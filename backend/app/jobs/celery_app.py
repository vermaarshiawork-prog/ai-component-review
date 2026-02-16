from __future__ import annotations
import os
from celery import Celery

BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

celery_app = Celery(
    "ai_review_jobs",
    broker=BROKER_URL,
    backend=RESULT_BACKEND,
)

# Ensure task modules are imported so workers register tasks
celery_app.conf.imports = ("app.jobs.tasks",)
celery_app.conf.include = ["app.jobs.tasks"]

celery_app.conf.task_routes = {
    "jobs.validation": {"queue": "validation"},
    "jobs.scan": {"queue": "scan"},
    "jobs.detectors": {"queue": "detectors"},
    "jobs.aggregate": {"queue": "aggregate"},
    "jobs.report": {"queue": "report"},
}

celery_app.conf.task_default_retry_delay = 15  # seconds
celery_app.conf.task_annotations = {
    "*": {"max_retries": 3}
}
