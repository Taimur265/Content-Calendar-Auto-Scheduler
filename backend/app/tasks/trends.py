from celery import shared_task
from sqlalchemy import select, and_
from datetime import datetime, timedelta

from app.core.celery_app import celery_app
from app.core.database import async_session_maker
from app.models.trend import Trend, TrendHistory, TrendType, TrendPlatform
from app.services.trend_service import (
    fetch_tiktok_trending_sounds,
    fetch_tiktok_trending_hashtags,
    fetch_youtube_trending_topics,
    calculate_velocity,
    calculate_prediction_score
)
from app.services.ai_service import analyze_trend_potential
import asyncio

def run_async(coro):
    """Helper to run async code in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

@celery_app.task(name="app.tasks.trends.fetch_tiktok_trends")
def fetch_tiktok_trends():
    """Fetch and store TikTok trends"""
    return run_async(_fetch_tiktok_trends())

async def _fetch_tiktok_trends():
    """Async implementation of TikTok trend fetching"""
    async with async_session_maker() as db:
        # Fetch trending sounds
        sounds = await fetch_tiktok_trending_sounds()

        # Fetch trending hashtags
        hashtags = await fetch_tiktok_trending_hashtags()

        all_trends = sounds + hashtags
        updated_count = 0
        new_count = 0

        for trend_data in all_trends:
            # Check if trend exists
            result = await db.execute(
                select(Trend)
                .where(
                    and_(
                        Trend.platform == trend_data["platform"],
                        Trend.external_id == trend_data.get("external_id")
                    )
                )
            )
            existing = result.scalar_one_or_none()

            if existing:
                # Calculate velocity
                hours_elapsed = (datetime.utcnow() - existing.last_updated).total_seconds() / 3600
                velocity = calculate_velocity(
                    trend_data.get("current_videos", 0),
                    existing.current_videos,
                    hours_elapsed
                )

                # Update existing trend
                existing.current_views = trend_data.get("current_views", existing.current_views)
                existing.current_videos = trend_data.get("current_videos", existing.current_videos)
                existing.velocity = velocity

                # Create history record
                history = TrendHistory(
                    trend_id=existing.id,
                    views=existing.current_views,
                    videos=existing.current_videos,
                    velocity=velocity
                )
                db.add(history)

                updated_count += 1
            else:
                # Create new trend
                trend = Trend(
                    platform=trend_data["platform"],
                    trend_type=trend_data["trend_type"],
                    name=trend_data["name"],
                    external_id=trend_data.get("external_id"),
                    current_views=trend_data.get("current_views", 0),
                    current_videos=trend_data.get("current_videos", 0),
                    velocity=0.0,
                    audio_url=trend_data.get("audio_url"),
                    thumbnail_url=trend_data.get("thumbnail_url"),
                    category=trend_data.get("category"),
                    description=trend_data.get("description"),
                    related_keywords=trend_data.get("related_keywords", [])
                )
                db.add(trend)
                new_count += 1

        await db.commit()
        return f"TikTok: {new_count} new, {updated_count} updated"

@celery_app.task(name="app.tasks.trends.fetch_youtube_trends")
def fetch_youtube_trends():
    """Fetch and store YouTube trends"""
    return run_async(_fetch_youtube_trends())

async def _fetch_youtube_trends():
    """Async implementation of YouTube trend fetching"""
    async with async_session_maker() as db:
        regions = ["US", "GB", "CA", "AU"]
        total_new = 0
        total_updated = 0

        for region in regions:
            topics = await fetch_youtube_trending_topics(region=region)

            for trend_data in topics:
                # Check if trend exists
                result = await db.execute(
                    select(Trend)
                    .where(
                        and_(
                            Trend.platform == trend_data["platform"],
                            Trend.external_id == trend_data.get("external_id")
                        )
                    )
                )
                existing = result.scalar_one_or_none()

                if existing:
                    # Calculate velocity
                    hours_elapsed = (datetime.utcnow() - existing.last_updated).total_seconds() / 3600
                    velocity = calculate_velocity(
                        trend_data.get("current_views", 0),
                        existing.current_views,
                        max(hours_elapsed, 0.1)
                    )

                    existing.current_views = trend_data.get("current_views", existing.current_views)
                    existing.velocity = velocity

                    # Create history
                    history = TrendHistory(
                        trend_id=existing.id,
                        views=existing.current_views,
                        videos=existing.current_videos,
                        velocity=velocity
                    )
                    db.add(history)

                    total_updated += 1
                else:
                    # Create new
                    trend = Trend(
                        platform=trend_data["platform"],
                        trend_type=trend_data["trend_type"],
                        name=trend_data["name"],
                        external_id=trend_data.get("external_id"),
                        current_views=trend_data.get("current_views", 0),
                        current_videos=trend_data.get("current_videos", 0),
                        velocity=0.0,
                        thumbnail_url=trend_data.get("thumbnail_url"),
                        region=trend_data.get("region"),
                        category=trend_data.get("category"),
                        description=trend_data.get("description"),
                        related_keywords=trend_data.get("related_keywords", [])
                    )
                    db.add(trend)
                    total_new += 1

        await db.commit()
        return f"YouTube: {total_new} new, {total_updated} updated"

@celery_app.task(name="app.tasks.trends.calculate_trend_predictions")
def calculate_trend_predictions():
    """Calculate prediction scores for all active trends"""
    return run_async(_calculate_trend_predictions())

async def _calculate_trend_predictions():
    """Async implementation of prediction calculation"""
    async with async_session_maker() as db:
        # Get all active trends
        result = await db.execute(
            select(Trend).where(Trend.is_active == True)
        )
        trends = result.scalars().all()

        for trend in trends:
            age_hours = (datetime.utcnow() - trend.first_seen).total_seconds() / 3600

            # Calculate prediction score
            score = calculate_prediction_score(
                trend.velocity,
                trend.current_videos,
                trend.current_views,
                age_hours
            )

            trend.prediction_score = score

        await db.commit()
        return f"Updated predictions for {len(trends)} trends"

@celery_app.task(name="app.tasks.trends.cleanup_old_trends")
def cleanup_old_trends():
    """Mark inactive trends and clean up old history"""
    return run_async(_cleanup_old_trends())

async def _cleanup_old_trends():
    """Async implementation of trend cleanup"""
    async with async_session_maker() as db:
        # Mark trends as inactive if not updated in 7 days
        cutoff = datetime.utcnow() - timedelta(days=7)

        result = await db.execute(
            select(Trend)
            .where(
                and_(
                    Trend.is_active == True,
                    Trend.last_updated < cutoff
                )
            )
        )
        old_trends = result.scalars().all()

        for trend in old_trends:
            trend.is_active = False

        # Delete history older than 30 days
        history_cutoff = datetime.utcnow() - timedelta(days=30)
        await db.execute(
            TrendHistory.__table__.delete().where(
                TrendHistory.recorded_at < history_cutoff
            )
        )

        await db.commit()
        return f"Marked {len(old_trends)} trends as inactive"
