from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
# Checked when the email is unknown, so a wrong email takes as long as a wrong password.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def make_token(user_id: str, kind: str, lifetime: timedelta, secret: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode({"sub": user_id, "typ": kind, "iat": now, "exp": now + lifetime}, secret, algorithm="HS256")


def read_token(token: str | None, kind: str, secret: str) -> str | None:
    """The user id inside a valid, unexpired token of this kind, otherwise None."""
    if not token:
        return None
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    return claims["sub"] if claims.get("typ") == kind else None
