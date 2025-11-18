from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.content import Platform

class PlatformConnectionCreate(BaseModel):
    platform: Platform
    access_token: str
    refresh_token: Optional[str] = None
    token_expires_at: Optional[datetime] = None
    scopes: Optional[List[str]] = []

class PlatformConnectionResponse(BaseModel):
    id: int
    user_id: int
    platform: Platform
    platform_user_id: Optional[str]
    platform_username: Optional[str]
    platform_display_name: Optional[str]
    platform_avatar_url: Optional[str]
    scopes: List[str]
    is_active: bool
    last_used: Optional[datetime]
    followers_count: int
    following_count: int
    created_at: datetime

    class Config:
        from_attributes = True

class PublishingLogResponse(BaseModel):
    id: int
    platform_connection_id: int
    content_id: int
    action: str
    status: str
    platform_response: Optional[dict]
    error_message: Optional[str]
    platform_post_id: Optional[str]
    platform_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
