from app.tasks.celery_app import celery_app
from app.db.database import async_session_maker
from app.models.models import Content, Profile
from sqlalchemy import delete
from datetime import datetime
import logging
import asyncio

logger = logging.getLogger(__name__)


@celery_app.task
def cleanup_expired_data():
    """
    Scheduled task to delete expired content and profiles.
    Ensures compliance with 48-hour retention policy.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    result = loop.run_until_complete(_cleanup_expired_data_async())
    loop.close()
    return result


async def _cleanup_expired_data_async():
    """Async implementation of cleanup."""
    now = datetime.utcnow()

    async with async_session_maker() as session:
        # Delete expired content
        content_stmt = delete(Content).where(Content.expires_at <= now)
        content_result = await session.execute(content_stmt)
        content_deleted = content_result.rowcount

        # Delete expired profiles
        profile_stmt = delete(Profile).where(Profile.expires_at <= now)
        profile_result = await session.execute(profile_stmt)
        profiles_deleted = profile_result.rowcount

        await session.commit()

        logger.info(
            f"Cleanup completed: {content_deleted} content items, {profiles_deleted} profiles deleted")

        return {
            "content_deleted": content_deleted,
            "profiles_deleted": profiles_deleted,
            "timestamp": now.isoformat()
        }


# Configure periodic task
celery_app.conf.beat_schedule = {
    'cleanup-expired-data': {
        'task': 'app.tasks.retention.cleanup_expired_data',
        'schedule': 3600.0,  # Run every hour
    },
}
