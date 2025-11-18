from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.content import ContentStatus, ContentType, Platform

class ContentVersionCreate(BaseModel):
    platform: Platform
    title: Optional[str] = None
    description: Optional[str] = None
    hashtags: Optional[List[str]] = []
    thumbnail_url: Optional[str] = None
    settings: Optional[dict] = {}

class ContentVersionResponse(BaseModel):
    id: int
    content_id: int
    platform: Platform
    title: Optional[str]
    description: Optional[str]
    hashtags: List[str]
    thumbnail_url: Optional[str]
    settings: dict
    created_at: datetime

    class Config:
        from_attributes = True

class ContentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    content_type: ContentType
    media_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    tags: Optional[List[str]] = []
    hashtags: Optional[List[str]] = []
    mentions: Optional[List[str]] = []
    versions: Optional[List[ContentVersionCreate]] = []

class ContentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    content_type: Optional[ContentType] = None
    status: Optional[ContentStatus] = None
    media_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    tags: Optional[List[str]] = None
    hashtags: Optional[List[str]] = None
    mentions: Optional[List[str]] = None

class ContentResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    content_type: ContentType
    status: ContentStatus
    media_url: Optional[str]
    thumbnail_url: Optional[str]
    tags: List[str]
    hashtags: List[str]
    mentions: List[str]
    views: int
    likes: int
    comments: int
    shares: int
    owner_id: int
    created_at: datetime
    updated_at: datetime
    versions: List[ContentVersionResponse] = []

    class Config:
        from_attributes = True

class ContentListResponse(BaseModel):
    items: List[ContentResponse]
    total: int
    page: int
    size: int

class ContentApprovalCreate(BaseModel):
    status: str  # approved, rejected
    comments: Optional[str] = None

class ContentApprovalResponse(BaseModel):
    id: int
    content_id: int
    approver_id: int
    status: str
    comments: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
