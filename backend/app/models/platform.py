from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base
from app.models.content import Platform

class PlatformConnection(Base):
    __tablename__ = "platform_connections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)

    # OAuth tokens
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)

    # Platform account info
    platform_user_id = Column(String)
    platform_username = Column(String)
    platform_display_name = Column(String)
    platform_avatar_url = Column(String)

    # Permissions/Scopes
    scopes = Column(JSON, default=list)

    # Status
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime)

    # Analytics cache
    followers_count = Column(Integer, default=0)
    following_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="platform_connections")
    publishing_logs = relationship("PublishingLog", back_populates="platform_connection")

class PublishingLog(Base):
    __tablename__ = "publishing_logs"

    id = Column(Integer, primary_key=True, index=True)
    platform_connection_id = Column(Integer, ForeignKey("platform_connections.id"), nullable=False)
    content_id = Column(Integer, ForeignKey("contents.id"), nullable=False)

    # Publishing details
    action = Column(String)  # publish, update, delete
    status = Column(String)  # success, failed

    # Response
    platform_response = Column(JSON)
    error_message = Column(Text)

    # Result
    platform_post_id = Column(String)
    platform_url = Column(String)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    platform_connection = relationship("PlatformConnection", back_populates="publishing_logs")
