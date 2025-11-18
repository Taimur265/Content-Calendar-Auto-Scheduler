from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "content_calendar",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.publishing",
        "app.tasks.notifications",
        "app.tasks.trends",
        "app.tasks.analytics"
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Scheduled tasks (Celery Beat)
celery_app.conf.beat_schedule = {
    # Check for scheduled content to publish every minute
    "check-scheduled-content": {
        "task": "app.tasks.publishing.check_scheduled_content",
        "schedule": 60.0,  # Every minute
    },
    # Fetch TikTok trends every 30 minutes
    "fetch-tiktok-trends": {
        "task": "app.tasks.trends.fetch_tiktok_trends",
        "schedule": crontab(minute="*/30"),
    },
    # Fetch YouTube trends every hour
    "fetch-youtube-trends": {
        "task": "app.tasks.trends.fetch_youtube_trends",
        "schedule": crontab(minute=0),
    },
    # Send reminder notifications every 5 minutes
    "send-reminders": {
        "task": "app.tasks.notifications.send_scheduled_reminders",
        "schedule": 300.0,  # Every 5 minutes
    },
    # Calculate trend predictions daily
    "calculate-trend-predictions": {
        "task": "app.tasks.trends.calculate_trend_predictions",
        "schedule": crontab(hour=0, minute=0),
    },
    # Update audience analytics daily
    "update-analytics": {
        "task": "app.tasks.analytics.update_audience_analytics",
        "schedule": crontab(hour=1, minute=0),
    },
}
