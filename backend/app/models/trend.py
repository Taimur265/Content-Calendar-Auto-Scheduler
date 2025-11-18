from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Enum, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.core.database import Base

class TrendType(str, enum.Enum):
    SOUND = "sound"
    HASHTAG = "hashtag"
    TOPIC = "topic"
    CHALLENGE = "challenge"
    FORMAT = "format"

class TrendPlatform(str, enum.Enum):
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"

class Trend(Base):
    __tablename__ = "trends"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(Enum(TrendPlatform), nullable=False)
    trend_type = Column(Enum(TrendType), nullable=False)

    # Trend identification
    name = Column(String(500), nullable=False)
    external_id = Column(String)  # Platform-specific ID

    # Metrics
    current_views = Column(Integer, default=0)
    current_videos = Column(Integer, default=0)
    velocity = Column(Float, default=0.0)  # Growth rate
    prediction_score = Column(Float, default=0.0)  # AI-predicted success

    # Metadata
    category = Column(String)
    region = Column(String)
    audio_url = Column(String)
    thumbnail_url = Column(String)

    # Analysis
    description = Column(Text)
    related_keywords = Column(JSON, default=list)

    # Status
    is_active = Column(Boolean, default=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    history = relationship("TrendHistory", back_populates="trend", cascade="all, delete-orphan")
    content_ideas = relationship("ContentIdea", back_populates="trend")

class TrendHistory(Base):
    __tablename__ = "trend_history"

    id = Column(Integer, primary_key=True, index=True)
    trend_id = Column(Integer, ForeignKey("trends.id"), nullable=False)

    # Snapshot metrics
    views = Column(Integer, default=0)
    videos = Column(Integer, default=0)
    velocity = Column(Float, default=0.0)
    rank = Column(Integer)

    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    trend = relationship("Trend", back_populates="history")

class ContentIdea(Base):
    __tablename__ = "content_ideas"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    trend_id = Column(Integer, ForeignKey("trends.id"))

    # AI-generated content brief
    title = Column(String(200), nullable=False)
    description = Column(Text)
    hook = Column(Text)  # Attention-grabbing opener
    key_points = Column(JSON, default=list)
    call_to_action = Column(String)

    # Suggested elements
    suggested_hashtags = Column(JSON, default=list)
    suggested_sounds = Column(JSON, default=list)
    estimated_duration = Column(Integer)  # In seconds

    # Scoring
    relevance_score = Column(Float, default=0.0)
    trend_alignment_score = Column(Float, default=0.0)

    # Status
    is_used = Column(Boolean, default=False)
    is_saved = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    trend = relationship("Trend", back_populates="content_ideas")
