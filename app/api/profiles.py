from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.models import TaskStatus, Profile, User
from app.tasks.profiling import profile_user_task
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["profiles"])


class ProfileRequest(BaseModel):
    username: str


class ProfileResponse(BaseModel):
    task_id: str
    username: str
    status: str
    message: str


class TaskStatusResponse(BaseModel):
    task_id: str
    username: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None


@router.post("/profile", response_model=ProfileResponse)
async def create_profile(
    request: ProfileRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Initiate profiling of a Reddit user.

    Returns a task_id that can be used to check the status.
    """
    username = request.username.strip()

    if not username:
        raise HTTPException(status_code=400, detail="Username cannot be empty")

    # Remove u/ prefix if present
    if username.startswith("u/"):
        username = username[2:]

    logger.info(f"Received profile request for: {username}")

    # Check if there's a recent profile
    stmt = (
        select(Profile)
        .join(User)
        .where(User.username == username)
        .order_by(Profile.created_at.desc())
        .limit(1)
    )
    recent_profile = await db.scalar(stmt)

    # If profile exists and is not expired, return existing
    if recent_profile and recent_profile.expires_at > recent_profile.created_at:
        return ProfileResponse(
            task_id="cached",
            username=username,
            status="completed",
            message="Using cached profile"
        )

    # Queue the profiling task
    task = profile_user_task.delay(username)

    # Create initial task status
    task_status = TaskStatus(
        id=task.id,
        username=username,
        status="pending"
    )
    db.add(task_status)
    await db.commit()

    logger.info(f"Queued profiling task {task.id} for {username}")

    return ProfileResponse(
        task_id=task.id,
        username=username,
        status="pending",
        message="Profile generation queued"
    )


@router.get("/profile/{task_id}", response_model=TaskStatusResponse)
async def get_profile_status(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get the status and result of a profiling task.
    """
    stmt = select(TaskStatus).where(TaskStatus.id == task_id)
    task_status = await db.scalar(stmt)

    if not task_status:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskStatusResponse(
        task_id=task_status.id,
        username=task_status.username,
        status=task_status.status,
        result=task_status.result,
        error=task_status.error,
        created_at=task_status.created_at.isoformat(),
        updated_at=task_status.updated_at.isoformat() if task_status.updated_at else None
    )


@router.get("/user/{username}", response_model=Dict[str, Any])
async def get_user_profile(
    username: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get the most recent profile for a user.
    """
    # Remove u/ prefix if present
    if username.startswith("u/"):
        username = username[2:]

    stmt = (
        select(Profile)
        .join(User)
        .where(User.username == username)
        .order_by(Profile.created_at.desc())
        .limit(1)
    )
    profile = await db.scalar(stmt)

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    return {
        "username": username,
        "summary": profile.summary,
        "interests": profile.interest_cloud,
        "ocean_scores": profile.ocean_scores,
        "created_at": profile.created_at.isoformat(),
        "expires_at": profile.expires_at.isoformat()
    }
