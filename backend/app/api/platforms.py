from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.content import Platform
from app.models.platform import PlatformConnection, PublishingLog
from app.schemas.platform import PlatformConnectionResponse, PublishingLogResponse

router = APIRouter()

@router.get("/connections", response_model=List[PlatformConnectionResponse])
async def list_connections(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PlatformConnection)
        .where(PlatformConnection.user_id == current_user.id)
    )

    return result.scalars().all()

@router.get("/connections/{platform}", response_model=PlatformConnectionResponse)
async def get_connection(
    platform: Platform,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PlatformConnection)
        .where(
            and_(
                PlatformConnection.user_id == current_user.id,
                PlatformConnection.platform == platform
            )
        )
    )
    connection = result.scalar_one_or_none()

    if not connection:
        raise HTTPException(status_code=404, detail="Platform connection not found")

    return connection

@router.get("/oauth/{platform}/url")
async def get_oauth_url(
    platform: Platform,
    current_user: User = Depends(get_current_user)
):
    """Get OAuth authorization URL for a platform"""
    redirect_uri = f"{settings.FRONTEND_URL}/oauth/callback/{platform.value}"

    if platform == Platform.TIKTOK:
        if not settings.TIKTOK_CLIENT_KEY:
            raise HTTPException(status_code=400, detail="TikTok not configured")

        # TikTok OAuth URL
        auth_url = (
            f"https://www.tiktok.com/v2/auth/authorize/"
            f"?client_key={settings.TIKTOK_CLIENT_KEY}"
            f"&scope=user.info.basic,video.upload,video.publish"
            f"&response_type=code"
            f"&redirect_uri={redirect_uri}"
            f"&state={current_user.id}"
        )
    elif platform in [Platform.YOUTUBE, Platform.YOUTUBE_SHORTS]:
        if not settings.YOUTUBE_CLIENT_ID:
            raise HTTPException(status_code=400, detail="YouTube not configured")

        # YouTube OAuth URL
        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth"
            f"?client_id={settings.YOUTUBE_CLIENT_ID}"
            f"&redirect_uri={redirect_uri}"
            f"&response_type=code"
            f"&scope=https://www.googleapis.com/auth/youtube.upload"
            f"&access_type=offline"
            f"&state={current_user.id}"
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported platform")

    return {"auth_url": auth_url}

@router.post("/oauth/{platform}/callback")
async def oauth_callback(
    platform: Platform,
    code: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Handle OAuth callback and store tokens"""
    import httpx

    redirect_uri = f"{settings.FRONTEND_URL}/oauth/callback/{platform.value}"

    if platform == Platform.TIKTOK:
        # Exchange code for tokens
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://open.tiktokapis.com/v2/oauth/token/",
                data={
                    "client_key": settings.TIKTOK_CLIENT_KEY,
                    "client_secret": settings.TIKTOK_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri
                }
            )

        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange code")

        token_data = response.json()

        # Get user info
        async with httpx.AsyncClient() as client:
            user_response = await client.get(
                "https://open.tiktokapis.com/v2/user/info/",
                headers={"Authorization": f"Bearer {token_data['access_token']}"},
                params={"fields": "open_id,display_name,avatar_url"}
            )

        user_info = user_response.json().get("data", {}).get("user", {})

        # Create or update connection
        result = await db.execute(
            select(PlatformConnection)
            .where(
                and_(
                    PlatformConnection.user_id == current_user.id,
                    PlatformConnection.platform == platform
                )
            )
        )
        connection = result.scalar_one_or_none()

        if not connection:
            connection = PlatformConnection(
                user_id=current_user.id,
                platform=platform
            )
            db.add(connection)

        connection.access_token = token_data.get("access_token")
        connection.refresh_token = token_data.get("refresh_token")
        connection.platform_user_id = user_info.get("open_id")
        connection.platform_display_name = user_info.get("display_name")
        connection.platform_avatar_url = user_info.get("avatar_url")
        connection.scopes = token_data.get("scope", "").split(",")
        connection.is_active = True

    elif platform in [Platform.YOUTUBE, Platform.YOUTUBE_SHORTS]:
        # Exchange code for tokens
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.YOUTUBE_CLIENT_ID,
                    "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri
                }
            )

        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange code")

        token_data = response.json()

        # Get user info
        async with httpx.AsyncClient() as client:
            user_response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {token_data['access_token']}"}
            )

        user_info = user_response.json()

        # Create or update connection
        result = await db.execute(
            select(PlatformConnection)
            .where(
                and_(
                    PlatformConnection.user_id == current_user.id,
                    PlatformConnection.platform == platform
                )
            )
        )
        connection = result.scalar_one_or_none()

        if not connection:
            connection = PlatformConnection(
                user_id=current_user.id,
                platform=platform
            )
            db.add(connection)

        connection.access_token = token_data.get("access_token")
        connection.refresh_token = token_data.get("refresh_token")
        connection.platform_user_id = user_info.get("id")
        connection.platform_display_name = user_info.get("name")
        connection.platform_avatar_url = user_info.get("picture")
        connection.is_active = True

    await db.commit()
    await db.refresh(connection)

    return {"message": "Platform connected successfully", "connection_id": connection.id}

@router.delete("/connections/{platform}")
async def disconnect_platform(
    platform: Platform,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PlatformConnection)
        .where(
            and_(
                PlatformConnection.user_id == current_user.id,
                PlatformConnection.platform == platform
            )
        )
    )
    connection = result.scalar_one_or_none()

    if not connection:
        raise HTTPException(status_code=404, detail="Platform connection not found")

    await db.delete(connection)
    await db.commit()

    return {"message": "Platform disconnected"}

@router.get("/logs", response_model=List[PublishingLogResponse])
async def list_publishing_logs(
    content_id: int = None,
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(PublishingLog)
        .join(PlatformConnection)
        .where(PlatformConnection.user_id == current_user.id)
    )

    if content_id:
        query = query.where(PublishingLog.content_id == content_id)

    query = query.order_by(PublishingLog.created_at.desc()).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()
