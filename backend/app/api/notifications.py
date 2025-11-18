from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.notification import Notification, NotificationPreference, NotificationType
from app.schemas.notification import NotificationResponse, NotificationPreferenceUpdate

router = APIRouter()

@router.get("/", response_model=List[NotificationResponse])
async def list_notifications(
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(Notification)
        .where(Notification.user_id == current_user.id)
    )

    if unread_only:
        query = query.where(Notification.is_read == False)

    query = query.order_by(Notification.created_at.desc()).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()

@router.get("/unread-count")
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import func
    result = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(
            and_(
                Notification.user_id == current_user.id,
                Notification.is_read == False
            )
        )
    )

    return {"unread_count": result}

@router.post("/{notification_id}/read")
async def mark_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Notification)
        .where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == current_user.id
            )
        )
    )
    notification = result.scalar_one_or_none()

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.is_read = True
    notification.read_at = datetime.utcnow()
    await db.commit()

    return {"message": "Notification marked as read"}

@router.post("/read-all")
async def mark_all_as_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await db.execute(
        update(Notification)
        .where(
            and_(
                Notification.user_id == current_user.id,
                Notification.is_read == False
            )
        )
        .values(is_read=True, read_at=datetime.utcnow())
    )
    await db.commit()

    return {"message": "All notifications marked as read"}

@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Notification)
        .where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == current_user.id
            )
        )
    )
    notification = result.scalar_one_or_none()

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    await db.delete(notification)
    await db.commit()

    return {"message": "Notification deleted"}

@router.get("/preferences", response_model=List[NotificationPreferenceUpdate])
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotificationPreference)
        .where(NotificationPreference.user_id == current_user.id)
    )
    preferences = result.scalars().all()

    # If no preferences exist, create defaults
    if not preferences:
        for ntype in NotificationType:
            pref = NotificationPreference(
                user_id=current_user.id,
                notification_type=ntype
            )
            db.add(pref)
        await db.commit()

        result = await db.execute(
            select(NotificationPreference)
            .where(NotificationPreference.user_id == current_user.id)
        )
        preferences = result.scalars().all()

    return preferences

@router.put("/preferences")
async def update_preferences(
    preference_update: NotificationPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(NotificationPreference)
        .where(
            and_(
                NotificationPreference.user_id == current_user.id,
                NotificationPreference.notification_type == preference_update.notification_type
            )
        )
    )
    preference = result.scalar_one_or_none()

    if not preference:
        # Create new preference
        preference = NotificationPreference(
            user_id=current_user.id,
            notification_type=preference_update.notification_type
        )
        db.add(preference)

    # Update fields
    if preference_update.email_enabled is not None:
        preference.email_enabled = preference_update.email_enabled
    if preference_update.slack_enabled is not None:
        preference.slack_enabled = preference_update.slack_enabled
    if preference_update.in_app_enabled is not None:
        preference.in_app_enabled = preference_update.in_app_enabled
    if preference_update.reminder_minutes_before is not None:
        preference.reminder_minutes_before = preference_update.reminder_minutes_before

    await db.commit()

    return {"message": "Preferences updated"}
