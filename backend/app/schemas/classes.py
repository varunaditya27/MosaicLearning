from __future__ import annotations

from datetime import datetime

from typing import Annotated

from pydantic import Field, StringConstraints

from app.schemas.base import Format, Request, Response

SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"
CLASS_ID = r"^cls_[A-Za-z0-9]+$"


class CreateClassRequest(Request):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=SLUG, max_length=120)


class JoinClassRequest(Request):
    # Case-insensitive on input; 0, O, 1 and I are not in the alphabet.
    code: str = Field(pattern=r"^[A-HJ-NP-Za-hj-np-z2-9]{6}$")


class ClassOut(Response):
    id: str
    name: str
    grade: int
    subject: str
    owner_id: str
    join_code: str | None = None
    member_count: int
    created_at: datetime


class ClassMemberOut(Response):
    user_id: str
    display_name: str
    joined_at: datetime


class PublishedMaterialOut(Response):
    content_id: str
    version_id: str
    class_id: str
    format: Format
    title: str
    published_at: datetime
