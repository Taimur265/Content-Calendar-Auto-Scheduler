from celery import shared_task
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta

from app.core.celery_app import celery_app
from app.core.database import async_session_maker
from app.models.content import Content, ContentStatus
from app.models.calendar import ScheduledPost
from app.models.platform import PlatformConnection, PublishingLog
from app.services.publishing_service import publish_content, refresh_platform_token
from app.services.notification_service import send_notification
from app.models.notification import NotificationType
import asyncio

def run_async(coro):
    """Helper to run async code in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

@celery_app.task(name="app.tasks.publishing.check_scheduled_content")
def check_scheduled_content():
    """Check for content due to be published"""
    return run_async(_check_scheduled_content())

async def _check_scheduled_content():
    """Async implementation of scheduled content check"""
    now = datetime.utcnow()
    window = now + timedelta(minutes=1)

    async with async_session_maker() as db:
        # Find posts scheduled for the next minute
        result = await db.execute(
            select(ScheduledPost)
            .options(selectinload(ScheduledPost.content))
            .where(
                and_(
                    ScheduledPost.scheduled_time <= window,
                    ScheduledPost.status == "scheduled"
                )
            )
        )
        posts = result.scalars().all()

        for post in posts:
            # Queue publishing task
            publish_scheduled_post.delay(post.id)

        return f"Queued {len(posts)} posts for publishing"

@celery_app.task(name="app.tasks.publishing.publish_scheduled_post")
def publish_scheduled_post(post_id: int):
    """Publish a specific scheduled post"""
    return run_async(_publish_scheduled_post(post_id))

async def _publish_scheduled_post(post_id: int):
    """Async implementation of post publishing"""
    async with async_session_maker() as db:
        # Get the scheduled post with content
        result = await db.execute(
            select(ScheduledPost)
            .options(selectinload(ScheduledPost.content))
            .where(ScheduledPost.id == post_id)
        )
        post = result.scalar_one_or_none()

        if not post:
            return f"Post {post_id} not found"

        if post.status != "scheduled":
            return f"Post {post_id} is not in scheduled status"

        content = post.content

        # Get platform connection
        result = await db.execute(
            select(PlatformConnection)
            .where(
                and_(
                    PlatformConnection.user_id == content.owner_id,
                    PlatformConnection.platform == post.platform,
                    PlatformConnection.is_active == True
                )
            )
        )
        connection = result.scalar_one_or_none()

        if not connection:
            post.status = "failed"
            post.error_message = "No active platform connection found"
            await db.commit()
            return f"No connection for post {post_id}"

        # Update status to publishing
        post.status = "publishing"
        content.status = ContentStatus.PUBLISHING
        await db.commit()

        # Attempt to publish
        try:
            result = await publish_content(content, connection, post.platform)

            # Create publishing log
            log = PublishingLog(
                platform_connection_id=connection.id,
                content_id=content.id,
                action="publish",
                status="success" if result["success"] else "failed",
                platform_response=result.get("response"),
                error_message=result.get("error"),
                platform_post_id=result.get("platform_post_id"),
                platform_url=result.get("platform_url")
            )
            db.add(log)

            if result["success"]:
                post.status = "published"
                post.published_time = datetime.utcnow()
                post.platform_post_id = result.get("platform_post_id")
                post.platform_url = result.get("platform_url")
                content.status = ContentStatus.PUBLISHED

                # Send success notification
                # Get user email for notification
                from app.models.user import User
                user_result = await db.execute(
                    select(User).where(User.id == content.owner_id)
                )
                user = user_result.scalar_one_or_none()

                if user:
                    await send_notification(
                        NotificationType.PUBLISH_SUCCESS,
                        user.email,
                        title=content.title,
                        platform=post.platform.value
                    )
            else:
                post.status = "failed"
                post.error_message = result.get("error", "Unknown error")
                content.status = ContentStatus.FAILED

                # Send failure notification
                from app.models.user import User
                user_result = await db.execute(
                    select(User).where(User.id == content.owner_id)
                )
                user = user_result.scalar_one_or_none()

                if user:
                    await send_notification(
                        NotificationType.PUBLISH_FAILED,
                        user.email,
                        title=content.title,
                        platform=post.platform.value,
                        error=result.get("error", "Unknown error")
                    )

            # Update connection last used
            connection.last_used = datetime.utcnow()
            await db.commit()

            return f"Post {post_id} {'published' if result['success'] else 'failed'}"

        except Exception as e:
            post.status = "failed"
            post.error_message = str(e)
            content.status = ContentStatus.FAILED
            await db.commit()
            return f"Error publishing post {post_id}: {e}"

@celery_app.task(name="app.tasks.publishing.retry_failed_post")
def retry_failed_post(post_id: int):
    """Retry a failed post"""
    return run_async(_retry_failed_post(post_id))

async def _retry_failed_post(post_id: int):
    """Async implementation of retry"""
    async with async_session_maker() as db:
        result = await db.execute(
            select(ScheduledPost).where(ScheduledPost.id == post_id)
        )
        post = result.scalar_one_or_none()

        if post and post.status == "failed":
            post.status = "scheduled"
            post.error_message = None
            await db.commit()

            # Queue for immediate publishing
            publish_scheduled_post.delay(post_id)
            return f"Retrying post {post_id}"

        return f"Post {post_id} not eligible for retry"
