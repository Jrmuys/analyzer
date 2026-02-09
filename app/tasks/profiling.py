from app.tasks.celery_app import celery_app
from app.services.reddit_client import reddit_client
from app.services.profiler import profiler_service
from app.core.rate_limiter import RateLimitException
from app.db.database import async_session_maker
from app.models.models import User, Profile, Content, TaskStatus
from sqlalchemy import select
from datetime import datetime, timedelta
import logging
import asyncio

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, autoretry_for=(RateLimitException,), retry_backoff=True, max_retries=5)
def profile_user_task(self, username: str):
    """
    Background task to profile a Reddit user.

    Steps:
    1. Fetch user history from Reddit
    2. Store content in database
    3. Generate profile summary using LLM
    4. Update task status
    """
    task_id = self.request.id

    try:
        # Run async operations in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            _profile_user_async(task_id, username))
        loop.close()

        return result

    except RateLimitException as e:
        logger.warning(f"Rate limit hit for {username}, will retry")
        raise

    except Exception as e:
        logger.error(f"Error profiling user {username}: {e}", exc_info=True)

        # Update task status
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_update_task_status(
            task_id, username, "failed", error=str(e)))
        loop.close()

        raise


async def _update_task_status(task_id: str, username: str, status: str, result=None, error=None):
    """Update task status in database."""
    async with async_session_maker() as session:
        stmt = select(TaskStatus).where(TaskStatus.id == task_id)
        db_task = await session.scalar(stmt)

        if not db_task:
            db_task = TaskStatus(id=task_id, username=username, status=status)
            session.add(db_task)
        else:
            db_task.status = status
            db_task.updated_at = datetime.utcnow()

        if result:
            db_task.result = result
        if error:
            db_task.error = error

        await session.commit()


async def _profile_user_async(task_id: str, username: str):
    """Async implementation of user profiling."""

    # Update status to in_progress
    await _update_task_status(task_id, username, "in_progress")

    logger.info(f"Starting profile for user: {username}")

    async with async_session_maker() as session:
        # Fetch user info
        try:
            user_about = await reddit_client.get_user_about(username)
            reddit_id = user_about.get("data", {}).get("id", "")
        except Exception as e:
            logger.error(f"Failed to fetch user info for {username}: {e}")
            raise

        # Check if user exists, create if not
        stmt = select(User).where(User.username == username)
        db_user = await session.scalar(stmt)

        if not db_user:
            db_user = User(reddit_id=reddit_id, username=username)
            session.add(db_user)
            await session.commit()
            await session.refresh(db_user)

        # Fetch user history
        logger.info(f"Fetching history for {username}")
        items = await reddit_client.fetch_user_history(username, max_items=500)

        # Store content
        logger.info(f"Storing {len(items)} items for {username}")
        expires_at = datetime.utcnow() + timedelta(hours=48)

        for item in items:
            data = item.get("data", {})
            kind = item.get("kind", "")
            fullname = f"{kind}_{data.get('id', '')}"

            # Check if content already exists
            stmt = select(Content).where(Content.reddit_fullname == fullname)
            existing = await session.scalar(stmt)

            if not existing:
                content = Content(
                    user_id=db_user.id,
                    reddit_fullname=fullname,
                    content_type="comment" if kind == "t1" else "submission",
                    title=data.get("title"),
                    body=data.get("body") or data.get("selftext"),
                    subreddit=data.get("subreddit"),
                    created_utc=data.get("created_utc", 0),
                    score=data.get("score", 0),
                    metadata_=data,
                    expires_at=expires_at
                )
                session.add(content)

        await session.commit()

        # Generate profile
        logger.info(f"Generating profile summary for {username}")
        summary = await profiler_service.generate_profile_summary(items, username)
        interests = await profiler_service.extract_interests(items)

        # Store profile
        profile = Profile(
            user_id=db_user.id,
            summary=summary,
            interest_cloud=interests,
            expires_at=expires_at
        )
        session.add(profile)
        await session.commit()

        result = {
            "username": username,
            "profile_id": profile.id,
            "summary": summary,
            "interests": interests,
            "items_analyzed": len(items)
        }

        # Update task status
        await _update_task_status(task_id, username, "completed", result=result)

        logger.info(f"Profile completed for {username}")
        return result
