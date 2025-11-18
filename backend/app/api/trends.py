from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.trend import Trend, TrendHistory, ContentIdea, TrendType, TrendPlatform
from app.schemas.trend import (
    TrendResponse, TrendListResponse, TrendHistoryResponse,
    ContentIdeaCreate, ContentIdeaResponse
)
from app.services.ai_service import generate_content_idea

router = APIRouter()

@router.get("/", response_model=TrendListResponse)
async def list_trends(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    platform: Optional[TrendPlatform] = None,
    trend_type: Optional[TrendType] = None,
    category: Optional[str] = None,
    region: Optional[str] = None,
    min_velocity: Optional[float] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Trend).where(Trend.is_active == True)

    if platform:
        query = query.where(Trend.platform == platform)
    if trend_type:
        query = query.where(Trend.trend_type == trend_type)
    if category:
        query = query.where(Trend.category == category)
    if region:
        query = query.where(Trend.region == region)
    if min_velocity:
        query = query.where(Trend.velocity >= min_velocity)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Get paginated results
    query = query.options(selectinload(Trend.history))
    query = query.offset((page - 1) * size).limit(size)
    query = query.order_by(Trend.prediction_score.desc())

    result = await db.execute(query)
    items = result.scalars().all()

    return TrendListResponse(
        items=items,
        total=total,
        page=page,
        size=size
    )

@router.get("/top", response_model=List[TrendResponse])
async def get_top_trends(
    platform: Optional[TrendPlatform] = None,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Trend).where(Trend.is_active == True)

    if platform:
        query = query.where(Trend.platform == platform)

    query = (
        query
        .options(selectinload(Trend.history))
        .order_by(Trend.prediction_score.desc())
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/sounds", response_model=List[TrendResponse])
async def get_trending_sounds(
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trending sounds/audio specifically for TikTok"""
    query = (
        select(Trend)
        .where(
            and_(
                Trend.platform == TrendPlatform.TIKTOK,
                Trend.trend_type == TrendType.SOUND,
                Trend.is_active == True
            )
        )
        .order_by(Trend.velocity.desc())
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/topics", response_model=List[TrendResponse])
async def get_trending_topics(
    platform: TrendPlatform = TrendPlatform.YOUTUBE,
    category: Optional[str] = None,
    region: Optional[str] = "US",
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trending topics for YouTube"""
    query = (
        select(Trend)
        .where(
            and_(
                Trend.platform == platform,
                Trend.trend_type == TrendType.TOPIC,
                Trend.is_active == True
            )
        )
    )

    if category:
        query = query.where(Trend.category == category)
    if region:
        query = query.where(Trend.region == region)

    query = query.order_by(Trend.velocity.desc()).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{trend_id}", response_model=TrendResponse)
async def get_trend(
    trend_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Trend)
        .options(selectinload(Trend.history))
        .where(Trend.id == trend_id)
    )
    trend = result.scalar_one_or_none()

    if not trend:
        raise HTTPException(status_code=404, detail="Trend not found")

    return trend

@router.get("/{trend_id}/history", response_model=List[TrendHistoryResponse])
async def get_trend_history(
    trend_id: int,
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(TrendHistory)
        .where(
            and_(
                TrendHistory.trend_id == trend_id,
                TrendHistory.recorded_at >= since
            )
        )
        .order_by(TrendHistory.recorded_at.asc())
    )

    return result.scalars().all()

@router.post("/generate-idea", response_model=ContentIdeaResponse)
async def generate_content_idea_endpoint(
    idea_request: ContentIdeaCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate AI content brief based on trend and niche"""
    # Get trend if provided
    trend = None
    if idea_request.trend_id:
        result = await db.execute(
            select(Trend).where(Trend.id == idea_request.trend_id)
        )
        trend = result.scalar_one_or_none()

    # Generate content idea using AI
    idea_data = await generate_content_idea(
        niche=idea_request.niche,
        trend=trend,
        style=idea_request.style,
        target_audience=idea_request.target_audience
    )

    # Create content idea record
    content_idea = ContentIdea(
        user_id=current_user.id,
        trend_id=idea_request.trend_id,
        title=idea_data["title"],
        description=idea_data["description"],
        hook=idea_data["hook"],
        key_points=idea_data["key_points"],
        call_to_action=idea_data["call_to_action"],
        suggested_hashtags=idea_data["suggested_hashtags"],
        suggested_sounds=idea_data.get("suggested_sounds", []),
        estimated_duration=idea_data.get("estimated_duration"),
        relevance_score=idea_data.get("relevance_score", 0.0),
        trend_alignment_score=idea_data.get("trend_alignment_score", 0.0)
    )
    db.add(content_idea)
    await db.commit()
    await db.refresh(content_idea)

    return content_idea

@router.get("/ideas/saved", response_model=List[ContentIdeaResponse])
async def get_saved_ideas(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ContentIdea)
        .where(
            and_(
                ContentIdea.user_id == current_user.id,
                ContentIdea.is_saved == True
            )
        )
        .order_by(ContentIdea.created_at.desc())
    )

    return result.scalars().all()

@router.post("/ideas/{idea_id}/save")
async def save_idea(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ContentIdea)
        .where(
            and_(
                ContentIdea.id == idea_id,
                ContentIdea.user_id == current_user.id
            )
        )
    )
    idea = result.scalar_one_or_none()

    if not idea:
        raise HTTPException(status_code=404, detail="Content idea not found")

    idea.is_saved = True
    await db.commit()

    return {"message": "Idea saved successfully"}

@router.get("/predictions/rising", response_model=List[TrendResponse])
async def get_rising_trends(
    platform: Optional[TrendPlatform] = None,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trends with highest prediction scores (likely to grow)"""
    query = (
        select(Trend)
        .where(
            and_(
                Trend.is_active == True,
                Trend.prediction_score >= 0.7
            )
        )
    )

    if platform:
        query = query.where(Trend.platform == platform)

    query = query.order_by(Trend.prediction_score.desc()).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()
