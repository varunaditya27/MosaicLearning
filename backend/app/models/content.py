from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at, now


class Content(Base):
    __tablename__ = "contents"
    # One job is sent for review once: each of its formats becomes at most one content item per teacher.
    __table_args__ = (Index("uq_contents_owner_job_format", "owner_id", text("(source ->> 'job_id')"), "format", unique=True,
                            postgresql_where=text("source ->> 'job_id' IS NOT NULL")),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    origin: Mapped[str] = mapped_column(String(20))  # self_generated | lecture_derived
    format: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    lecture_id: Mapped[str | None] = mapped_column(String(40))
    # What the material was generated from (transcript, grade, subject, language, job id); needed to regenerate it.
    source: Mapped[dict | None] = mapped_column(JSONB)
    latest_version_number: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = created_at()


class ContentVersion(Base):
    __tablename__ = "content_versions"
    __table_args__ = (UniqueConstraint("content_id", "version_number"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("contents.id", ondelete="CASCADE"), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(10))  # generated | revised
    revision_feedback: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="generated")  # generated | approved
    material: Mapped[dict] = mapped_column(JSONB)  # contracts/schemas/generated-content.json material
    created_at: Mapped[datetime] = created_at()


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("contents.id", ondelete="CASCADE"), index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # draft | pending | approved | changes_requested
    ai_review_passed: Mapped[bool] = mapped_column(Boolean)
    feedback: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


class PublishedMaterial(Base):
    """One pinned version of a content item in one class."""

    __tablename__ = "published_materials"

    content_id: Mapped[str] = mapped_column(ForeignKey("contents.id", ondelete="CASCADE"), primary_key=True)
    class_id: Mapped[str] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), primary_key=True, index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"))
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
