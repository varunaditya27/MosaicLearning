from __future__ import annotations

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict

Role = Literal["student", "teacher"]
Format = Literal["explanation", "notes", "quiz", "slides", "answer"]
ReviewStatus = Literal["draft", "pending", "approved", "changes_requested"]


class Request(BaseModel):
    """Unknown request fields are rejected with 400 (contracts/README.md)."""

    model_config = ConfigDict(extra="forbid")


class Response(BaseModel):
    model_config = ConfigDict(from_attributes=True)


T = TypeVar("T")


class Page(Response, Generic[T]):
    """Cursor pagination: {items, next_cursor} (contracts/README.md). `next_cursor` is null on the last page."""

    items: list[T]
    next_cursor: str | None
