"""Tests run against a real PostgreSQL (the compose `db` service) in a throwaway database, not a mock."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import Settings, get_settings
from app.main import create_app
from app.models import Base

CSRF = {"X-Requested-With": "mosaic"}
TEST_DB = "mosaic_test"


@pytest.fixture(scope="session")
def database_url() -> str:
    admin_url = make_url(get_settings().database_url)
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    admin.dispose()
    url = admin_url.set(database=TEST_DB).render_as_string(hide_password=False)
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()
    return url


@pytest.fixture
def client(database_url: str):
    settings = Settings(database_url=database_url, cookie_secure=False)  # TestClient talks plain http
    with TestClient(create_app(settings), headers=CSRF) as c:
        yield c
        engine = create_engine(database_url)
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE users CASCADE"))
        engine.dispose()


def make_client(app_client: TestClient) -> TestClient:
    """A second browser: the same app, its own cookies."""
    return TestClient(app_client.app, headers=CSRF)


def register(c: TestClient, role: str, email: str | None = None) -> dict:
    email = email or f"{role}@example.com"
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "mosaic123", "display_name": role.title(), "role": role})
    assert r.status_code == 201, r.text
    return r.json()
