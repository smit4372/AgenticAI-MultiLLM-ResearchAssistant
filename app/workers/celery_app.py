import os

from celery import Celery
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "autoresearch",
    broker=os.getenv(
        "REDIS_URL",
        "redis://127.0.0.1:6379/0",
    ),
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    timezone="UTC",
    enable_utc=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_default_queue="research",
    task_soft_time_limit=240,
    task_time_limit=300,
    broker_transport_options={
        "visibility_timeout": 600,
        "socket_connect_timeout": 5,
        "socket_timeout": 5,
    },
    broker_connection_timeout=5,
    beat_schedule={
        "recover-research-jobs": {
            "task": "research.recover",
            "schedule": 30.0,
            "options": {
                "queue": "maintenance",
                "expires": 25,
            },
        },
    },
)
