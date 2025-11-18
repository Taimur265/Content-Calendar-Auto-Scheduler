from celery import shared_task
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta

from app.core.celery_app import celery_app
from app.core.database import async_session_maker
from app.models.calendar import ScheduledPost
from app.models.content import Content
from app.models.user import User
from app.models.notification import Notification, NotificationPreference, NotificationType, NotificationChannel
from app.services.notification_service import send_notification, send_email, send_slack_message
import asyncio

def run_async(coro):
    """Helper to run async code in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

@celery_app.task(name="app.tasks.notifications.send_scheduled_reminders")
def send_scheduled_reminders():
    """Send reminders for upcoming scheduled posts"""
    return run_async(_send_scheduled_reminders())

async def _send_scheduled_reminders():
    """Async implementation of reminder sending"""
    now = datetime.utcnow()

    async with async_session_maker() as db:
        # Get all scheduled posts with reminders not sent
        result = await db.execute(
            select(ScheduledPost)
            .options(selectinload(ScheduledPost.content))
            .where(
                and_(
                    ScheduledPost.status == "scheduled",
                    ScheduledPost.reminder_sent == False,
                    ScheduledPost.reminder_time != None,
                    ScheduledPost.reminder_time <= now
                )
            )
        )
        posts = result.scalars().all()

        sent_count = 0
        for post in posts:
            content = post.content

            # Get user
            user_result = await db.execute(
                select(User).where(User.id == content.owner_id)
            )
            user = user_result.scalar_one_or_none()

            if not user:
                continue

            # Get notification preferences
            pref_result = await db.execute(
                select(NotificationPreference)
                .where(
                    and_(
                        NotificationPreference.user_id == user.id,
                        NotificationPreference.notification_type == NotificationType.REMINDER
                    )
                )
            )
            pref = pref_result.scalar_one_or_none()

            email_enabled = pref.email_enabled if pref else True
            slack_enabled = pref.slack_enabled if pref else False

            # Send notification
            await send_notification(
                NotificationType.REMINDER,
                user.email,
                email_enabled=email_enabled,
                slack_enabled=slack_enabled,
                title=content.title,
                scheduled_time=post.scheduled_time.strftime("%Y-%m-%d %H:%M UTC")
            )

            # Create in-app notification
            notification = Notification(
                user_id=user.id,
                notification_type=NotificationType.REMINDER,
                title=f"Upcoming: {content.title}",
                message=f"Your content is scheduled to publish at {post.scheduled_time.strftime('%H:%M UTC')}",
                channel=NotificationChannel.IN_APP,
                is_sent=True,
                sent_at=now,
                metadata={
                    "content_id": content.id,
                    "scheduled_post_id": post.id
                }
            )
            db.add(notification)

            # Mark reminder as sent
            post.reminder_sent = True
            sent_count += 1

        await db.commit()
        return f"Sent {sent_count} reminders"

@celery_app.task(name="app.tasks.notifications.send_approval_request")
def send_approval_request(content_id: int, approver_ids: list):
    """Send approval request notifications"""
    return run_async(_send_approval_request(content_id, approver_ids))

async def _send_approval_request(content_id: int, approver_ids: list):
    """Async implementation of approval request"""
    async with async_session_maker() as db:
        # Get content and author
        result = await db.execute(
            select(Content)
            .options(selectinload(Content.owner))
            .where(Content.id == content_id)
        )
        content = result.scalar_one_or_none()

        if not content:
            return "Content not found"

        # Get approvers
        result = await db.execute(
            select(User).where(User.id.in_(approver_ids))
        )
        approvers = result.scalars().all()

        for approver in approvers:
            # Send notification
            await send_notification(
                NotificationType.APPROVAL_REQUEST,
                approver.email,
                title=content.title,
                author=content.owner.full_name or content.owner.username
            )

            # Create in-app notification
            notification = Notification(
                user_id=approver.id,
                notification_type=NotificationType.APPROVAL_REQUEST,
                title=f"Approval Required: {content.title}",
                message=f"Content from {content.owner.username} needs your approval",
                channel=NotificationChannel.IN_APP,
                is_sent=True,
                sent_at=datetime.utcnow(),
                metadata={"content_id": content_id}
            )
            db.add(notification)

        await db.commit()
        return f"Sent approval requests to {len(approvers)} approvers"

@celery_app.task(name="app.tasks.notifications.send_trend_alert")
def send_trend_alert(user_id: int, trend_name: str, velocity: float):
    """Send trend alert notification"""
    return run_async(_send_trend_alert(user_id, trend_name, velocity))

async def _send_trend_alert(user_id: int, trend_name: str, velocity: float):
    """Async implementation of trend alert"""
    async with async_session_maker() as db:
        # Get user
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return "User not found"

        # Check preferences
        pref_result = await db.execute(
            select(NotificationPreference)
            .where(
                and_(
                    NotificationPreference.user_id == user.id,
                    NotificationPreference.notification_type == NotificationType.TREND_ALERT
                )
            )
        )
        pref = pref_result.scalar_one_or_none()

        if pref and not pref.in_app_enabled:
            return "Trend alerts disabled"

        # Create notification
        notification = Notification(
            user_id=user.id,
            notification_type=NotificationType.TREND_ALERT,
            title=f"Trending: {trend_name}",
            message=f"This trend is growing at {velocity:.1f} videos/hour",
            channel=NotificationChannel.IN_APP,
            is_sent=True,
            sent_at=datetime.utcnow(),
            metadata={"trend_name": trend_name, "velocity": velocity}
        )
        db.add(notification)
        await db.commit()

        return f"Sent trend alert for {trend_name}"
