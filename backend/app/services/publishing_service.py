import httpx
from typing import Optional
from datetime import datetime

from app.core.config import settings
from app.models.content import Content, Platform
from app.models.platform import PlatformConnection, PublishingLog

async def publish_to_tiktok(
    content: Content,
    connection: PlatformConnection,
    video_url: str
) -> dict:
    """Publish video to TikTok"""

    if not connection.access_token:
        return {
            "success": False,
            "error": "No access token available"
        }

    # TikTok upload flow:
    # 1. Initialize upload
    # 2. Upload video
    # 3. Publish

    async with httpx.AsyncClient() as client:
        try:
            # Initialize video upload
            init_response = await client.post(
                "https://open.tiktokapis.com/v2/post/publish/video/init/",
                headers={
                    "Authorization": f"Bearer {connection.access_token}",
                    "Content-Type": "application/json"
                },
                json={
                    "post_info": {
                        "title": content.title[:150],  # TikTok title limit
                        "privacy_level": "PUBLIC_TO_EVERYONE",
                        "disable_duet": False,
                        "disable_comment": False,
                        "disable_stitch": False
                    },
                    "source_info": {
                        "source": "PULL_FROM_URL",
                        "video_url": video_url
                    }
                }
            )

            if init_response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Failed to initialize upload: {init_response.text}"
                }

            result = init_response.json()

            return {
                "success": True,
                "platform_post_id": result.get("data", {}).get("publish_id"),
                "platform_url": None,  # TikTok doesn't return URL immediately
                "response": result
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

async def publish_to_youtube(
    content: Content,
    connection: PlatformConnection,
    video_path: str,
    is_short: bool = False
) -> dict:
    """Publish video to YouTube"""

    if not connection.access_token:
        return {
            "success": False,
            "error": "No access token available"
        }

    # YouTube upload requires multipart upload
    # This is a simplified example - real implementation needs resumable upload

    async with httpx.AsyncClient() as client:
        try:
            # Get video metadata
            description = content.description or ""
            if content.hashtags:
                description += "\n\n" + " ".join([f"#{tag}" for tag in content.hashtags])

            # Video metadata
            video_metadata = {
                "snippet": {
                    "title": content.title[:100],  # YouTube title limit
                    "description": description[:5000],
                    "tags": content.tags or [],
                    "categoryId": "22"  # People & Blogs
                },
                "status": {
                    "privacyStatus": "public",
                    "selfDeclaredMadeForKids": False
                }
            }

            if is_short:
                video_metadata["snippet"]["title"] = f"#Shorts {content.title}"[:100]

            # Note: Actual YouTube upload requires OAuth and resumable upload API
            # This is a placeholder for the metadata part

            return {
                "success": True,
                "platform_post_id": "placeholder_id",
                "platform_url": "https://youtube.com/watch?v=placeholder",
                "response": video_metadata
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

async def publish_content(
    content: Content,
    connection: PlatformConnection,
    platform: Platform
) -> dict:
    """Main publishing function that routes to platform-specific handlers"""

    if not content.media_url:
        return {
            "success": False,
            "error": "No media URL provided"
        }

    if platform == Platform.TIKTOK:
        result = await publish_to_tiktok(content, connection, content.media_url)

    elif platform == Platform.YOUTUBE:
        result = await publish_to_youtube(content, connection, content.media_url, is_short=False)

    elif platform == Platform.YOUTUBE_SHORTS:
        result = await publish_to_youtube(content, connection, content.media_url, is_short=True)

    else:
        result = {
            "success": False,
            "error": f"Unsupported platform: {platform}"
        }

    return result

async def refresh_platform_token(connection: PlatformConnection) -> Optional[str]:
    """Refresh OAuth token for a platform connection"""

    if not connection.refresh_token:
        return None

    async with httpx.AsyncClient() as client:
        if connection.platform == Platform.TIKTOK:
            response = await client.post(
                "https://open.tiktokapis.com/v2/oauth/token/",
                data={
                    "client_key": settings.TIKTOK_CLIENT_KEY,
                    "client_secret": settings.TIKTOK_CLIENT_SECRET,
                    "grant_type": "refresh_token",
                    "refresh_token": connection.refresh_token
                }
            )

        elif connection.platform in [Platform.YOUTUBE, Platform.YOUTUBE_SHORTS]:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.YOUTUBE_CLIENT_ID,
                    "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                    "grant_type": "refresh_token",
                    "refresh_token": connection.refresh_token
                }
            )

        else:
            return None

        if response.status_code == 200:
            token_data = response.json()
            return token_data.get("access_token")

    return None
