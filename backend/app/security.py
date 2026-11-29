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


def make_token(user_id: str, kind: str, lifetime: timedelta, secret: str, epoch: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode({"sub": user_id, "typ": kind, "ver": epoch, "iat": now, "exp": now + lifetime}, secret, algorithm="HS256")


def read_token(token: str | None, kind: str, secret: str, *, expired_ok: bool = False) -> tuple[str, int] | None:
    """The user id and session epoch inside a valid token of this kind, otherwise None. `expired_ok` accepts an expired
    one, for signing out with a session that has just run out."""
    if not token:
        return None
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"], options={"verify_exp": not expired_ok})
    except jwt.PyJWTError:
        return None
    if claims.get("typ") != kind or not isinstance(claims.get("ver"), int):
        return None
    return claims["sub"], claims["ver"]
