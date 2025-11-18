from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.content import Content, ContentStatus, Platform
from app.models.calendar import ScheduledPost, TimeSlot
from app.schemas.calendar import (
    ScheduledPostCreate, ScheduledPostUpdate, ScheduledPostResponse,
    TimeSlotCreate, TimeSlotResponse, OptimalTimeResponse
)

router = APIRouter()

@router.post("/schedule", response_model=ScheduledPostResponse)
async def schedule_post(
    schedule_data: ScheduledPostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify content exists and user owns it
    result = await db.execute(select(Content).where(Content.id == schedule_data.content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    if content.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    # Create scheduled post
    scheduled_post = ScheduledPost(
        content_id=schedule_data.content_id,
        platform=schedule_data.platform,
        scheduled_time=schedule_data.scheduled_time,
        reminder_time=schedule_data.reminder_time
    )
    db.add(scheduled_post)

    # Update content status
    content.status = ContentStatus.SCHEDULED

    await db.commit()
    await db.refresh(scheduled_post)

    return scheduled_post

@router.get("/scheduled", response_model=List[ScheduledPostResponse])
async def list_scheduled_posts(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    platform: Optional[Platform] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Build query
    query = (
        select(ScheduledPost)
        .join(Content)
        .where(Content.owner_id == current_user.id)
    )

    if start_date:
        query = query.where(ScheduledPost.scheduled_time >= start_date)
    if end_date:
        query = query.where(ScheduledPost.scheduled_time <= end_date)
    if platform:
        query = query.where(ScheduledPost.platform == platform)

    query = query.order_by(ScheduledPost.scheduled_time.asc())

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/scheduled/{post_id}", response_model=ScheduledPostResponse)
async def get_scheduled_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ScheduledPost)
        .join(Content)
        .where(
            and_(
                ScheduledPost.id == post_id,
                Content.owner_id == current_user.id
            )
        )
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Scheduled post not found")

    return post

@router.put("/scheduled/{post_id}", response_model=ScheduledPostResponse)
async def update_scheduled_post(
    post_id: int,
    update_data: ScheduledPostUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ScheduledPost)
        .join(Content)
        .where(
            and_(
                ScheduledPost.id == post_id,
                Content.owner_id == current_user.id
            )
        )
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Scheduled post not found")

    # Update fields
    if update_data.scheduled_time:
        post.scheduled_time = update_data.scheduled_time
    if update_data.reminder_time:
        post.reminder_time = update_data.reminder_time

    await db.commit()
    await db.refresh(post)

    return post

@router.delete("/scheduled/{post_id}")
async def delete_scheduled_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ScheduledPost)
        .join(Content)
        .where(
            and_(
                ScheduledPost.id == post_id,
                Content.owner_id == current_user.id
            )
        )
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Scheduled post not found")

    await db.delete(post)
    await db.commit()

    return {"message": "Scheduled post deleted"}

@router.get("/optimal-times", response_model=List[OptimalTimeResponse])
async def get_optimal_times(
    platform: Platform,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Get user's optimal time slots for the platform
    result = await db.execute(
        select(TimeSlot)
        .where(
            and_(
                TimeSlot.user_id == current_user.id,
                TimeSlot.platform == platform,
                TimeSlot.is_optimal == True
            )
        )
        .order_by(TimeSlot.engagement_score.desc())
    )
    slots = result.scalars().all()

    if not slots:
        # Return default optimal times based on general best practices
        return [
            OptimalTimeResponse(
                platform=platform,
                day_of_week=1,  # Tuesday
                hour=12,
                minute=0,
                engagement_score=0.85,
                reason="General best practice: Lunchtime engagement peak"
            ),
            OptimalTimeResponse(
                platform=platform,
                day_of_week=3,  # Thursday
                hour=18,
                minute=0,
                engagement_score=0.80,
                reason="General best practice: After-work engagement peak"
            ),
            OptimalTimeResponse(
                platform=platform,
                day_of_week=5,  # Saturday
                hour=10,
                minute=0,
                engagement_score=0.75,
                reason="General best practice: Weekend morning engagement"
            ),
        ]

    return [
        OptimalTimeResponse(
            platform=slot.platform,
            day_of_week=slot.day_of_week,
            hour=slot.hour,
            minute=slot.minute,
            engagement_score=slot.engagement_score,
            reason="Based on your audience analytics"
        )
        for slot in slots
    ]

@router.post("/time-slots", response_model=TimeSlotResponse)
async def create_time_slot(
    slot_data: TimeSlotCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    slot = TimeSlot(
        user_id=current_user.id,
        platform=slot_data.platform,
        day_of_week=slot_data.day_of_week,
        hour=slot_data.hour,
        minute=slot_data.minute
    )
    db.add(slot)
    await db.commit()
    await db.refresh(slot)

    return slot

@router.get("/time-slots", response_model=List[TimeSlotResponse])
async def list_time_slots(
    platform: Optional[Platform] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(TimeSlot).where(TimeSlot.user_id == current_user.id)

    if platform:
        query = query.where(TimeSlot.platform == platform)

    result = await db.execute(query)
    return result.scalars().all()
