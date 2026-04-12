from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "theseer",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.scrape",
        "app.tasks.prices",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.tasks.scrape.*": {"queue": "scrape"},
        "app.tasks.prices.*": {"queue": "prices"},
    },
    beat_schedule={
        # Update prices for all tracked tokens every 5 minutes
        "update-prices": {
            "task": "app.tasks.prices.update_all_prices",
            "schedule": 300,  # 5 minutes
            "options": {"queue": "prices"},
        },
        # Re-scrape all monitored chats every hour
        "scrape-all-chats": {
            "task": "app.tasks.scrape.scrape_all_sessions",
            "schedule": 3600,  # 1 hour
            "options": {"queue": "scrape"},
        },
    },
)
