from __future__ import annotations

from datetime import datetime

import email_validator
from typing import Annotated

from pydantic import EmailStr, Field, StringConstraints

from app.schemas.base import Request, Response, Role

# The email checker rejects reserved names such as .test by default. Those can never be real addresses, and the
# demo accounts use one (docs/DEV-CREDENTIALS.md), so they are allowed.
email_validator.TEST_ENVIRONMENT = True


class RegisterRequest(Request):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    role: Role


class LoginRequest(Request):
    email: EmailStr
    password: str


class UserOut(Response):
    id: str
    email: str
    display_name: str
    role: Role
    created_at: datetime
