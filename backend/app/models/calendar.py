from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base
from app.models.content import Platform

class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("contents.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)

    # Scheduling
    scheduled_time = Column(DateTime, nullable=False, index=True)
    published_time = Column(DateTime)

    # Status
    status = Column(String, default="scheduled")  # scheduled, publishing, published, failed
    error_message = Column(String)

    # Platform response
    platform_post_id = Column(String)
    platform_url = Column(String)

    # Reminder
    reminder_sent = Column(Boolean, default=False)
    reminder_time = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="scheduled_posts")

class TimeSlot(Base):
    __tablename__ = "time_slots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)

    # Day of week (0=Monday, 6=Sunday)
    day_of_week = Column(Integer, nullable=False)

    # Time (stored as hour and minute)
    hour = Column(Integer, nullable=False)
    minute = Column(Integer, default=0)

    # Analytics-based score
    engagement_score = Column(Float, default=0.0)
    is_optimal = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
