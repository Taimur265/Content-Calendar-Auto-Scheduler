from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.core.database import Base

class ContentStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"

class ContentType(str, enum.Enum):
    VIDEO = "video"
    SHORT = "short"
    REEL = "reel"
    POST = "post"
    STORY = "story"

class Platform(str, enum.Enum):
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    YOUTUBE_SHORTS = "youtube_shorts"

class Content(Base):
    __tablename__ = "contents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    content_type = Column(Enum(ContentType), nullable=False)
    status = Column(Enum(ContentStatus), default=ContentStatus.DRAFT)

    # Media
    media_url = Column(String)
    thumbnail_url = Column(String)

    # Metadata
    tags = Column(JSON, default=list)
    hashtags = Column(JSON, default=list)
    mentions = Column(JSON, default=list)

    # Analytics
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)

    # Ownership
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="contents")
    versions = relationship("ContentVersion", back_populates="content", cascade="all, delete-orphan")
    scheduled_posts = relationship("ScheduledPost", back_populates="content", cascade="all, delete-orphan")
    approvals = relationship("ContentApproval", back_populates="content", cascade="all, delete-orphan")

class ContentVersion(Base):
    __tablename__ = "content_versions"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("contents.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)

    # Platform-specific content
    title = Column(String(200))
    description = Column(Text)
    hashtags = Column(JSON, default=list)
    thumbnail_url = Column(String)

    # Platform-specific settings
    settings = Column(JSON, default=dict)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="versions")

class ContentApproval(Base):
    __tablename__ = "content_approvals"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("contents.id"), nullable=False)
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    status = Column(String, default="pending")  # pending, approved, rejected
    comments = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="approvals")
    approver = relationship("User", back_populates="approvals")
