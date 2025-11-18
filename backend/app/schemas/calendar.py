from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.content import Platform

class ScheduledPostCreate(BaseModel):
    content_id: int
    platform: Platform
    scheduled_time: datetime
    reminder_time: Optional[datetime] = None

class ScheduledPostUpdate(BaseModel):
    scheduled_time: Optional[datetime] = None
    reminder_time: Optional[datetime] = None

class ScheduledPostResponse(BaseModel):
    id: int
    content_id: int
    platform: Platform
    scheduled_time: datetime
    published_time: Optional[datetime]
    status: str
    error_message: Optional[str]
    platform_post_id: Optional[str]
    platform_url: Optional[str]
    reminder_sent: bool
    reminder_time: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class TimeSlotCreate(BaseModel):
    platform: Platform
    day_of_week: int
    hour: int
    minute: int = 0

class TimeSlotResponse(BaseModel):
    id: int
    user_id: int
    platform: Platform
    day_of_week: int
    hour: int
    minute: int
    engagement_score: float
    is_optimal: bool
    created_at: datetime

    class Config:
        from_attributes = True

class OptimalTimeResponse(BaseModel):
    platform: Platform
    day_of_week: int
    hour: int
    minute: int
    engagement_score: float
    reason: str
