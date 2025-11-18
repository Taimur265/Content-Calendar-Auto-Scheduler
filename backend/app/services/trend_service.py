import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import json
import re

from app.core.config import settings
from app.models.trend import TrendType, TrendPlatform

async def fetch_tiktok_trending_sounds() -> List[Dict]:
    """Fetch trending sounds from TikTok"""
    # Note: This uses web scraping as TikTok's official API has limited trend access
    # In production, consider using official API or authorized data providers

    trends = []

    try:
        async with httpx.AsyncClient() as client:
            # TikTok's discover page for trending sounds
            response = await client.get(
                "https://www.tiktok.com/api/discover/trending_sounds/",
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                params={
                    "count": 50
                }
            )

            if response.status_code == 200:
                data = response.json()

                for item in data.get("sounds", []):
                    trends.append({
                        "platform": TrendPlatform.TIKTOK,
                        "trend_type": TrendType.SOUND,
                        "name": item.get("title", "Unknown"),
                        "external_id": item.get("id"),
                        "current_videos": item.get("usageCount", 0),
                        "audio_url": item.get("playUrl"),
                        "thumbnail_url": item.get("coverThumb"),
                        "category": "music"
                    })

    except Exception as e:
        print(f"Error fetching TikTok trends: {e}")

    # Return sample data if API fails
    if not trends:
        trends = [
            {
                "platform": TrendPlatform.TIKTOK,
                "trend_type": TrendType.SOUND,
                "name": "Trending Sound #1",
                "external_id": "sample_1",
                "current_videos": 150000,
                "category": "music"
            },
            {
                "platform": TrendPlatform.TIKTOK,
                "trend_type": TrendType.SOUND,
                "name": "Trending Sound #2",
                "external_id": "sample_2",
                "current_videos": 120000,
                "category": "viral"
            }
        ]

    return trends

async def fetch_tiktok_trending_hashtags() -> List[Dict]:
    """Fetch trending hashtags from TikTok"""
    trends = []

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.tiktok.com/api/discover/trending_challenges/",
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )

            if response.status_code == 200:
                data = response.json()

                for item in data.get("challenges", []):
                    trends.append({
                        "platform": TrendPlatform.TIKTOK,
                        "trend_type": TrendType.HASHTAG,
                        "name": f"#{item.get('title', '')}",
                        "external_id": item.get("id"),
                        "current_views": item.get("viewCount", 0),
                        "current_videos": item.get("videoCount", 0),
                        "description": item.get("description"),
                        "thumbnail_url": item.get("coverThumb")
                    })

    except Exception as e:
        print(f"Error fetching TikTok hashtags: {e}")

    return trends

async def fetch_youtube_trending_topics(
    region: str = "US",
    category: Optional[str] = None
) -> List[Dict]:
    """Fetch trending topics from YouTube"""
    trends = []

    if not settings.YOUTUBE_API_KEY:
        # Return sample data if no API key
        return [
            {
                "platform": TrendPlatform.YOUTUBE,
                "trend_type": TrendType.TOPIC,
                "name": "Trending Topic #1",
                "external_id": "yt_sample_1",
                "current_views": 5000000,
                "region": region,
                "category": category or "general"
            }
        ]

    try:
        async with httpx.AsyncClient() as client:
            params = {
                "part": "snippet,statistics",
                "chart": "mostPopular",
                "regionCode": region,
                "maxResults": 50,
                "key": settings.YOUTUBE_API_KEY
            }

            if category:
                # Map category name to YouTube category ID
                category_map = {
                    "music": "10",
                    "gaming": "20",
                    "entertainment": "24",
                    "news": "25",
                    "sports": "17",
                    "education": "27",
                    "science": "28",
                    "howto": "26"
                }
                if category.lower() in category_map:
                    params["videoCategoryId"] = category_map[category.lower()]

            response = await client.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params=params
            )

            if response.status_code == 200:
                data = response.json()

                for item in data.get("items", []):
                    snippet = item.get("snippet", {})
                    stats = item.get("statistics", {})

                    # Extract keywords from title and description
                    title = snippet.get("title", "")
                    keywords = extract_keywords(title)

                    trends.append({
                        "platform": TrendPlatform.YOUTUBE,
                        "trend_type": TrendType.TOPIC,
                        "name": title,
                        "external_id": item.get("id"),
                        "current_views": int(stats.get("viewCount", 0)),
                        "description": snippet.get("description", "")[:500],
                        "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                        "region": region,
                        "category": snippet.get("categoryId"),
                        "related_keywords": keywords
                    })

    except Exception as e:
        print(f"Error fetching YouTube trends: {e}")

    return trends

def extract_keywords(text: str) -> List[str]:
    """Extract potential keywords from text"""
    # Remove special characters and split
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

    # Filter common words
    stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out'}
    keywords = [w for w in words if w not in stop_words]

    return list(set(keywords))[:10]

def calculate_velocity(
    current_value: int,
    previous_value: int,
    hours_elapsed: float = 1.0
) -> float:
    """Calculate growth velocity (rate of change per hour)"""
    if previous_value == 0:
        return float(current_value) if current_value > 0 else 0.0

    change = current_value - previous_value
    velocity = change / hours_elapsed

    return round(velocity, 2)

def calculate_prediction_score(
    velocity: float,
    current_videos: int,
    current_views: int,
    age_hours: float
) -> float:
    """Calculate prediction score for trend potential"""
    score = 0.0

    # Velocity factor (higher velocity = higher score)
    if velocity > 1000:
        score += 0.4
    elif velocity > 100:
        score += 0.3
    elif velocity > 10:
        score += 0.2
    else:
        score += 0.1

    # Video count factor (sweet spot is not too high, not too low)
    if 1000 <= current_videos <= 50000:
        score += 0.3  # Good opportunity window
    elif current_videos < 1000:
        score += 0.2  # Early but risky
    else:
        score += 0.1  # Saturated

    # View to video ratio (engagement indicator)
    if current_videos > 0:
        engagement = current_views / current_videos
        if engagement > 10000:
            score += 0.2
        elif engagement > 1000:
            score += 0.15
        else:
            score += 0.05

    # Age factor (newer trends get bonus)
    if age_hours < 24:
        score += 0.1
    elif age_hours < 72:
        score += 0.05

    return min(score, 1.0)
