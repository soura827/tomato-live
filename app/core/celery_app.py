import os
import ssl
from celery import Celery

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://127.0.0.1:6379/0"
)

celery_app = Celery(
    "tomato_live",
    broker=REDIS_URL,
    backend=REDIS_URL
)

redis_ssl_config = (
    {"ssl_cert_reqs": ssl.CERT_REQUIRED}
    if REDIS_URL.startswith("rediss://")
    else None
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_use_ssl=redis_ssl_config,
    redis_backend_use_ssl=redis_ssl_config,
)

celery_app.conf.imports = ("app.tasks.order_tasks",)