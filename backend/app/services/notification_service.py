import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import httpx
from typing import Optional

from app.core.config import settings
from app.models.notification import NotificationType

async def send_email(
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
):
    """Send email notification"""
    if not all([settings.SMTP_HOST, settings.SMTP_USER, settings.SMTP_PASSWORD]):
        print(f"Email not configured. Would send to {to_email}: {subject}")
        return

    message = MIMEMultipart("alternative")
    message["From"] = settings.EMAIL_FROM or settings.SMTP_USER
    message["To"] = to_email
    message["Subject"] = subject

    # Add plain text
    message.attach(MIMEText(body, "plain"))

    # Add HTML if provided
    if html_body:
        message.attach(MIMEText(html_body, "html"))

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            use_tls=True
        )
    except Exception as e:
        print(f"Failed to send email: {e}")
        raise

async def send_slack_message(
    message: str,
    channel: Optional[str] = None,
    blocks: Optional[list] = None
):
    """Send Slack notification"""
    if not settings.SLACK_WEBHOOK_URL:
        print(f"Slack not configured. Would send: {message}")
        return

    payload = {"text": message}

    if blocks:
        payload["blocks"] = blocks

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.SLACK_WEBHOOK_URL,
                json=payload
            )
            response.raise_for_status()
    except Exception as e:
        print(f"Failed to send Slack message: {e}")
        raise

def get_notification_template(
    notification_type: NotificationType,
    **kwargs
) -> dict:
    """Get notification template based on type"""

    templates = {
        NotificationType.REMINDER: {
            "subject": "Content Reminder: {title}",
            "body": "Your content '{title}' is scheduled to publish at {scheduled_time}.",
            "slack_message": ":bell: *Reminder*: '{title}' scheduled for {scheduled_time}"
        },
        NotificationType.APPROVAL_REQUEST: {
            "subject": "Content Approval Required: {title}",
            "body": "New content '{title}' requires your approval.",
            "slack_message": ":memo: *Approval Needed*: '{title}' from {author}"
        },
        NotificationType.APPROVAL_STATUS: {
            "subject": "Content {status}: {title}",
            "body": "Your content '{title}' has been {status}.",
            "slack_message": ":white_check_mark: Your content '{title}' was {status}"
        },
        NotificationType.PUBLISH_SUCCESS: {
            "subject": "Content Published: {title}",
            "body": "Your content '{title}' has been successfully published to {platform}.",
            "slack_message": ":rocket: *Published*: '{title}' is now live on {platform}!"
        },
        NotificationType.PUBLISH_FAILED: {
            "subject": "Publishing Failed: {title}",
            "body": "Failed to publish '{title}' to {platform}. Error: {error}",
            "slack_message": ":x: *Failed*: '{title}' could not be published. {error}"
        },
        NotificationType.TREND_ALERT: {
            "subject": "Trending: {trend_name}",
            "body": "A new trend '{trend_name}' is gaining traction in your niche!",
            "slack_message": ":fire: *Trending*: '{trend_name}' - {velocity} growth rate"
        },
        NotificationType.COMPETITOR_ALERT: {
            "subject": "Competitor Activity: {competitor}",
            "body": "Your competitor {competitor} just posted new content.",
            "slack_message": ":eyes: *Competitor Alert*: {competitor} posted new content"
        }
    }

    template = templates.get(notification_type, {
        "subject": "Notification",
        "body": "You have a new notification.",
        "slack_message": "You have a new notification."
    })

    # Format templates with kwargs
    return {
        "subject": template["subject"].format(**kwargs),
        "body": template["body"].format(**kwargs),
        "slack_message": template["slack_message"].format(**kwargs)
    }

async def send_notification(
    notification_type: NotificationType,
    user_email: str,
    email_enabled: bool = True,
    slack_enabled: bool = False,
    **kwargs
):
    """Send notification through configured channels"""

    template = get_notification_template(notification_type, **kwargs)

    if email_enabled and user_email:
        await send_email(
            to_email=user_email,
            subject=template["subject"],
            body=template["body"]
        )

    if slack_enabled:
        await send_slack_message(template["slack_message"])
