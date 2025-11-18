from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.core.database import Base

class NotificationType(str, enum.Enum):
    REMINDER = "reminder"
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_STATUS = "approval_status"
    PUBLISH_SUCCESS = "publish_success"
    PUBLISH_FAILED = "publish_failed"
    TREND_ALERT = "trend_alert"
    COMPETITOR_ALERT = "competitor_alert"

class NotificationChannel(str, enum.Enum):
    EMAIL = "email"
    SLACK = "slack"
    IN_APP = "in_app"

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Notification details
    notification_type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text)

    # Delivery
    channel = Column(Enum(NotificationChannel), default=NotificationChannel.IN_APP)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime)

    # Read status
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime)

    # Metadata
    metadata = Column(JSON, default=dict)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notifications")

class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Preferences by type
    notification_type = Column(Enum(NotificationType), nullable=False)

    # Channels
    email_enabled = Column(Boolean, default=True)
    slack_enabled = Column(Boolean, default=False)
    in_app_enabled = Column(Boolean, default=True)

    # Timing
    reminder_minutes_before = Column(Integer, default=30)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notification_preferences")
