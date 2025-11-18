import json
from typing import Optional
from openai import AsyncOpenAI
from app.core.config import settings
from app.models.trend import Trend

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None

async def generate_content_idea(
    niche: str,
    trend: Optional[Trend] = None,
    style: Optional[str] = None,
    target_audience: Optional[str] = None
) -> dict:
    """Generate AI-powered content brief based on trend and niche"""

    if not client:
        # Return a template if no API key
        return {
            "title": f"Content idea for {niche}",
            "description": f"Create engaging content about {niche}",
            "hook": f"Did you know this about {niche}?",
            "key_points": [
                "Key insight #1",
                "Key insight #2",
                "Call to action"
            ],
            "call_to_action": "Follow for more tips!",
            "suggested_hashtags": [f"#{niche.replace(' ', '')}", "#trending", "#fyp"],
            "suggested_sounds": [],
            "estimated_duration": 30,
            "relevance_score": 0.7,
            "trend_alignment_score": 0.5
        }

    # Build prompt
    trend_context = ""
    if trend:
        trend_context = f"""
Current Trend Information:
- Name: {trend.name}
- Type: {trend.trend_type.value}
- Platform: {trend.platform.value}
- Current Views: {trend.current_views}
- Velocity Score: {trend.velocity}
- Related Keywords: {', '.join(trend.related_keywords or [])}
"""

    prompt = f"""You are a social media content strategist. Generate a detailed content brief for a short-form video.

Niche/Topic: {niche}
{trend_context}
Target Audience: {target_audience or 'General audience'}
Style: {style or 'Engaging and informative'}

Create a content brief with the following structure (respond in JSON format):
{{
    "title": "Catchy title for the content",
    "description": "Brief description of what the content will cover",
    "hook": "Attention-grabbing opening line (first 3 seconds)",
    "key_points": ["Point 1", "Point 2", "Point 3"],
    "call_to_action": "What viewers should do after watching",
    "suggested_hashtags": ["#hashtag1", "#hashtag2"],
    "suggested_sounds": ["Sound suggestion if applicable"],
    "estimated_duration": 30,
    "relevance_score": 0.85,
    "trend_alignment_score": 0.90
}}

Make it engaging, authentic, and optimized for the platform. Focus on providing value to the audience."""

    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a social media content strategist. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )

        content = response.choices[0].message.content

        # Parse JSON response
        # Handle potential markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        return json.loads(content.strip())

    except Exception as e:
        # Return fallback on error
        return {
            "title": f"Content idea for {niche}",
            "description": f"Create engaging content about {niche}",
            "hook": f"Here's something interesting about {niche}!",
            "key_points": [
                "Share valuable insights",
                "Engage with your audience",
                "End with a strong CTA"
            ],
            "call_to_action": "Follow for more!",
            "suggested_hashtags": [f"#{niche.replace(' ', '')}", "#content", "#fyp"],
            "suggested_sounds": [],
            "estimated_duration": 30,
            "relevance_score": 0.6,
            "trend_alignment_score": 0.4
        }

async def analyze_trend_potential(trend: Trend) -> float:
    """Analyze a trend's potential for content creation"""

    if not client:
        # Simple heuristic-based scoring
        score = 0.5

        # Velocity factor
        if trend.velocity > 100:
            score += 0.3
        elif trend.velocity > 50:
            score += 0.2
        elif trend.velocity > 10:
            score += 0.1

        # Video count factor
        if trend.current_videos > 100000:
            score += 0.1
        elif trend.current_videos > 10000:
            score += 0.05

        return min(score, 1.0)

    prompt = f"""Analyze this social media trend and predict its potential:

Trend: {trend.name}
Type: {trend.trend_type.value}
Platform: {trend.platform.value}
Current Videos: {trend.current_videos}
Current Views: {trend.current_views}
Velocity (growth rate): {trend.velocity}
Category: {trend.category or 'Unknown'}

Rate this trend's potential on a scale of 0.0 to 1.0. Consider:
- Growth velocity
- Audience engagement potential
- Content creation opportunity
- Longevity prediction

Respond with just a number between 0.0 and 1.0."""

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=10
        )

        score_text = response.choices[0].message.content.strip()
        return float(score_text)

    except Exception:
        return 0.5
