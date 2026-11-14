from __future__ import annotations

import base64
from collections.abc import Sequence
from typing import Any, TypeVar

from sqlalchemy import Select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.errors import validation_error

T = TypeVar("T")


def _encode(value: str) -> str:
    return base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")


def _decode(cursor: str) -> str:
    try:
        return base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True).decode()
    except ValueError:  # includes binascii.Error and UnicodeDecodeError
        raise validation_error("/cursor", "is not a valid cursor") from None


def paginate(
    db: Session,
    stmt: Select[Any],
    key: InstrumentedAttribute[str],
    cursor: str | None,
    limit: int,
    *,
    newest_first: bool = True,
) -> tuple[Sequence[Any], str | None]:
    """A page ordered by one unique, sortable column. ULID ids sort by creation time, so ids work as the key."""
    if cursor:
        after = _decode(cursor)
        stmt = stmt.where(key < after if newest_first else key > after)
    rows = db.scalars(stmt.order_by(key.desc() if newest_first else key.asc()).limit(limit + 1)).all()
    if len(rows) <= limit:
        return rows, None
    rows = rows[:limit]
    return rows, _encode(getattr(rows[-1], key.key))
