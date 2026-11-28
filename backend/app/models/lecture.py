from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at


class Lecture(Base):
    """Who owns a lecture. The audio, the transcript and the transcription itself live in the content engine; this row
    is what keeps one teacher's lectures out of another's list."""

    __tablename__ = "lectures"
    __table_args__ = (UniqueConstraint("owner_id", "idempotency_key"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # the engine's lecture id
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(36))  # the upload's; lectures claimed later have none
    created_at: Mapped[datetime] = created_at()
