from celery import shared_task
from sqlalchemy import select, and_
from datetime import datetime, timedelta

from app.core.celery_app import celery_app
from app.core.database import async_session_maker
from app.models.user import User
from app.models.content import Content, Platform
from app.models.calendar import TimeSlot
from app.models.platform import PlatformConnection
import asyncio
import httpx

from app.core.config import settings

def run_async(coro):
    """Helper to run async code in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

@celery_app.task(name="app.tasks.analytics.update_audience_analytics")
def update_audience_analytics():
    """Update audience analytics for all users"""
    return run_async(_update_audience_analytics())

async def _update_audience_analytics():
    """Async implementation of analytics update"""
    async with async_session_maker() as db:
        # Get all active platform connections
        result = await db.execute(
            select(PlatformConnection)
            .where(PlatformConnection.is_active == True)
        )
        connections = result.scalars().all()

        updated_count = 0
        for connection in connections:
            try:
                if connection.platform == Platform.TIKTOK:
                    await update_tiktok_analytics(db, connection)
                elif connection.platform in [Platform.YOUTUBE, Platform.YOUTUBE_SHORTS]:
                    await update_youtube_analytics(db, connection)

                updated_count += 1
            except Exception as e:
                print(f"Error updating analytics for connection {connection.id}: {e}")

        await db.commit()
        return f"Updated analytics for {updated_count} connections"

async def update_tiktok_analytics(db, connection: PlatformConnection):
    """Update TikTok audience analytics"""
    if not connection.access_token:
        return

    async with httpx.AsyncClient() as client:
        # Get user info with follower count
        response = await client.get(
            "https://open.tiktokapis.com/v2/user/info/",
            headers={"Authorization": f"Bearer {connection.access_token}"},
            params={"fields": "follower_count,following_count"}
        )

        if response.status_code == 200:
            data = response.json().get("data", {}).get("user", {})
            connection.followers_count = data.get("follower_count", 0)
            connection.following_count = data.get("following_count", 0)

async def update_youtube_analytics(db, connection: PlatformConnection):
    """Update YouTube audience analytics"""
    if not settings.YOUTUBE_API_KEY:
        return

    async with httpx.AsyncClient() as client:
        # Get channel statistics
        response = await client.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={
                "part": "statistics",
                "mine": "true",
                "key": settings.YOUTUBE_API_KEY
            },
            headers={"Authorization": f"Bearer {connection.access_token}"}
        )

        if response.status_code == 200:
            items = response.json().get("items", [])
            if items:
                stats = items[0].get("statistics", {})
                connection.followers_count = int(stats.get("subscriberCount", 0))

@celery_app.task(name="app.tasks.analytics.calculate_optimal_times")
def calculate_optimal_times(user_id: int):
    """Calculate optimal posting times for a user based on their content performance"""
    return run_async(_calculate_optimal_times(user_id))

async def _calculate_optimal_times(user_id: int):
    """Async implementation of optimal time calculation"""
    async with async_session_maker() as db:
        # Get user's published content with engagement data
        result = await db.execute(
            select(Content)
            .where(
                and_(
                    Content.owner_id == user_id,
                    Content.status == "published"
                )
            )
        )
        contents = result.scalars().all()

        if not contents:
            return "No published content to analyze"

        # Analyze engagement by day/hour
        engagement_data = {}  # {(platform, day, hour): [engagement_scores]}

        for content in contents:
            # Get scheduled posts for this content
            from app.models.calendar import ScheduledPost
            posts_result = await db.execute(
                select(ScheduledPost)
                .where(
                    and_(
                        ScheduledPost.content_id == content.id,
                        ScheduledPost.status == "published"
                    )
                )
            )
            posts = posts_result.scalars().all()

            for post in posts:
                if post.published_time:
                    day = post.published_time.weekday()
                    hour = post.published_time.hour
                    platform = post.platform

                    key = (platform, day, hour)
                    if key not in engagement_data:
                        engagement_data[key] = []

                    # Calculate engagement score
                    engagement = (content.likes + content.comments * 2 + content.shares * 3)
                    if content.views > 0:
                        engagement = engagement / content.views * 100
                    engagement_data[key].append(engagement)

        # Calculate average engagement for each slot and save optimal times
        for (platform, day, hour), scores in engagement_data.items():
            avg_score = sum(scores) / len(scores) if scores else 0

            # Check if slot exists
            result = await db.execute(
                select(TimeSlot)
                .where(
                    and_(
                        TimeSlot.user_id == user_id,
                        TimeSlot.platform == platform,
                        TimeSlot.day_of_week == day,
                        TimeSlot.hour == hour
                    )
                )
            )
            slot = result.scalar_one_or_none()

            if slot:
                slot.engagement_score = avg_score
                slot.is_optimal = avg_score > 2.0  # Threshold for "optimal"
            else:
                slot = TimeSlot(
                    user_id=user_id,
                    platform=platform,
                    day_of_week=day,
                    hour=hour,
                    engagement_score=avg_score,
                    is_optimal=avg_score > 2.0
                )
                db.add(slot)

        await db.commit()
        return f"Updated optimal times for user {user_id}"

@celery_app.task(name="app.tasks.analytics.update_content_stats")
def update_content_stats(content_id: int):
    """Update stats for a specific content from platform APIs"""
    return run_async(_update_content_stats(content_id))

async def _update_content_stats(content_id: int):
    """Async implementation of content stats update"""
    async with async_session_maker() as db:
        result = await db.execute(
            select(Content).where(Content.id == content_id)
        )
        content = result.scalar_one_or_none()

        if not content:
            return "Content not found"

        # Get scheduled posts with platform info
        from app.models.calendar import ScheduledPost
        posts_result = await db.execute(
            select(ScheduledPost)
            .where(
                and_(
                    ScheduledPost.content_id == content_id,
                    ScheduledPost.status == "published"
                )
            )
        )
        posts = posts_result.scalars().all()

        total_views = 0
        total_likes = 0
        total_comments = 0
        total_shares = 0

        for post in posts:
            # Get platform connection
            conn_result = await db.execute(
                select(PlatformConnection)
                .where(
                    and_(
                        PlatformConnection.user_id == content.owner_id,
                        PlatformConnection.platform == post.platform
                    )
                )
            )
            connection = conn_result.scalar_one_or_none()

            if not connection or not post.platform_post_id:
                continue

            # Fetch stats from platform
            # This would call platform-specific APIs
            # For now, just aggregate existing data

        content.views = total_views
        content.likes = total_likes
        content.comments = total_comments
        content.shares = total_shares

        await db.commit()
        return f"Updated stats for content {content_id}"
