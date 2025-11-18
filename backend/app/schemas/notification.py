from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.notification import NotificationType, NotificationChannel

class NotificationResponse(BaseModel):
    id: int
    user_id: int
    notification_type: NotificationType
    title: str
    message: Optional[str]
    channel: NotificationChannel
    is_sent: bool
    sent_at: Optional[datetime]
    is_read: bool
    read_at: Optional[datetime]
    metadata: dict
    created_at: datetime

    class Config:
        from_attributes = True

class NotificationPreferenceUpdate(BaseModel):
    notification_type: NotificationType
    email_enabled: Optional[bool] = None
    slack_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None
    reminder_minutes_before: Optional[int] = None
