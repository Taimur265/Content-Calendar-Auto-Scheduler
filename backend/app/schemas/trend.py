from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.trend import TrendType, TrendPlatform

class TrendHistoryResponse(BaseModel):
    id: int
    trend_id: int
    views: int
    videos: int
    velocity: float
    rank: Optional[int]
    recorded_at: datetime

    class Config:
        from_attributes = True

class TrendResponse(BaseModel):
    id: int
    platform: TrendPlatform
    trend_type: TrendType
    name: str
    external_id: Optional[str]
    current_views: int
    current_videos: int
    velocity: float
    prediction_score: float
    category: Optional[str]
    region: Optional[str]
    audio_url: Optional[str]
    thumbnail_url: Optional[str]
    description: Optional[str]
    related_keywords: List[str]
    is_active: bool
    first_seen: datetime
    last_updated: datetime
    history: List[TrendHistoryResponse] = []

    class Config:
        from_attributes = True

class TrendListResponse(BaseModel):
    items: List[TrendResponse]
    total: int
    page: int
    size: int

class ContentIdeaCreate(BaseModel):
    trend_id: Optional[int] = None
    niche: str
    style: Optional[str] = None
    target_audience: Optional[str] = None

class ContentIdeaResponse(BaseModel):
    id: int
    user_id: int
    trend_id: Optional[int]
    title: str
    description: Optional[str]
    hook: Optional[str]
    key_points: List[str]
    call_to_action: Optional[str]
    suggested_hashtags: List[str]
    suggested_sounds: List[str]
    estimated_duration: Optional[int]
    relevance_score: float
    trend_alignment_score: float
    is_used: bool
    is_saved: bool
    created_at: datetime

    class Config:
        from_attributes = True
