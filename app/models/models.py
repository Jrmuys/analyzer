from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, JSON, Float, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reddit_id = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    profiles = relationship(
        "Profile", back_populates="user", cascade="all, delete-orphan")
    content = relationship("Content", back_populates="user",
                           cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    summary = Column(Text, nullable=True)
    ocean_scores = Column(JSON, nullable=True)  # {"openness": 0.75, ...}
    # [{phrase: "gaming", weight: 0.8}]
    interest_cloud = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="profiles")

    __table_args__ = (
        Index("ix_profiles_expires_at", "expires_at"),
    )


class Content(Base):
    __tablename__ = "content"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    reddit_fullname = Column(String, unique=True, nullable=False, index=True)
    content_type = Column(String, nullable=False)  # "comment" or "submission"
    title = Column(String, nullable=True)
    body = Column(Text, nullable=True)
    subreddit = Column(String, nullable=True)
    created_utc = Column(Integer, nullable=False)
    score = Column(Integer, default=0)
    metadata_ = Column("metadata", JSON, nullable=True)
    ingested_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="content")

    __table_args__ = (
        Index("ix_content_expires_at", "expires_at"),
        Index("ix_content_user_created", "user_id", "created_utc"),
    )


class TaskStatus(Base):
    __tablename__ = "task_status"

    id = Column(String, primary_key=True)  # Celery task_id
    username = Column(String, nullable=False, index=True)
    # "pending", "in_progress", "completed", "failed"
    status = Column(String, nullable=False)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
