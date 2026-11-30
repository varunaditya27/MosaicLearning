from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from app.models import UserSession
from app.models.base import now
from tests.conftest import CSRF, make_client, register


def test_register_sets_one_httponly_session_cookie_and_me_works(client):
    user = register(client, "teacher")
    assert "password" not in user and user["id"].startswith("usr_")
    cookies = client.post("/api/v1/auth/login", json={"email": "teacher@example.com", "password": "mosaic123"}).headers.get_list("set-cookie")
    session = [c for c in cookies if c.startswith("mosaic_session=")]
    assert len(session) == 1 and "HttpOnly" in session[0] and "Path=/" in session[0] and "SameSite=lax" in session[0]
    assert "Max-Age=1209600" in session[0]  # 14 days, the hard limit
    assert client.get("/api/v1/users/me").json()["email"] == "teacher@example.com"


def test_state_changing_request_needs_the_csrf_header(client):
    r = TestClient(client.app).post("/api/v1/auth/logout")
    assert r.status_code == 403 and r.json()["code"] == "forbidden"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_duplicate_email_is_409_and_wrong_password_is_401(client):
    register(client, "student")
    dup = client.post("/api/v1/auth/register", json={"email": "STUDENT@example.com", "password": "mosaic123", "display_name": "x", "role": "student"})
    assert dup.status_code == 409 and dup.json()["code"] == "conflict"
    bad = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "wrong-password"})
    nobody = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"})
    assert bad.status_code == nobody.status_code == 401 and bad.json()["detail"] == nobody.json()["detail"]


def test_validation_is_400_with_field_pointers_and_unknown_fields_are_rejected(client):
    r = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "short", "display_name": "x", "role": "student", "admin": True})
    body = r.json()
    assert r.status_code == 400 and body["code"] == "validation_failed"
    assert {"/password", "/admin"} <= {e["field"] for e in body["errors"]}


def test_protected_routes_need_a_session_and_logout_clears_it(client):
    assert client.get("/api/v1/users/me").status_code == 401
    register(client, "student")
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/users/me").status_code == 401


def test_logout_ends_this_browser_only_and_a_copied_cookie_dies_with_it(client):
    register(client, "student")
    copied = TestClient(client.app, headers=CSRF, cookies={"mosaic_session": client.cookies["mosaic_session"]})
    phone = make_client(client)
    phone.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"})
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert copied.get("/api/v1/users/me").status_code == 401
    assert phone.get("/api/v1/users/me").status_code == 200


def test_logout_all_ends_every_session_of_the_person(client):
    register(client, "student")
    phone = make_client(client)
    phone.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"})
    assert client.post("/api/v1/auth/logout-all").status_code == 204
    assert client.get("/api/v1/users/me").status_code == 401 and phone.get("/api/v1/users/me").status_code == 401


def test_signing_in_again_replaces_the_browsers_session(client):
    register(client, "student")
    before = client.cookies["mosaic_session"]
    client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"})
    assert client.cookies["mosaic_session"] != before
    assert TestClient(client.app, cookies={"mosaic_session": before}).get("/api/v1/users/me").status_code == 401


@pytest.mark.parametrize("column, age", [("last_seen_at", timedelta(hours=48)), ("expires_at", timedelta(seconds=-1))])
def test_a_session_ends_when_idle_too_long_or_past_its_limit(client, column, age):
    register(client, "student")
    with client.app.state.sessions() as db:
        moment = (now() - age) if column == "last_seen_at" else now() + age
        db.execute(update(UserSession).values({column: moment}))
        db.commit()
    assert client.get("/api/v1/users/me").status_code == 401
    with client.app.state.sessions() as db:
        assert db.scalar(select(func.count()).select_from(UserSession)) == 0  # the dead session is removed


def test_only_a_hash_of_the_cookie_is_stored(client):
    register(client, "student")
    with client.app.state.sessions() as db:
        stored = db.scalar(select(UserSession.token_hash))
    assert stored != client.cookies["mosaic_session"] and len(stored) == 64


def test_ten_wrong_passwords_pause_sign_in_for_that_email(client):
    register(client, "student")
    wrong = {"email": "student@example.com", "password": "not-the-password"}
    for _ in range(10):
        assert client.post("/api/v1/auth/login", json=wrong).status_code == 401
    paused = client.post("/api/v1/auth/login", json={**wrong, "password": "mosaic123"})
    assert paused.status_code == 429 and paused.json()["code"] == "rate_limited"
    assert int(paused.headers["retry-after"]) == paused.json()["retry_after_seconds"] > 0
    register(client, "teacher")  # another email is not affected
    assert client.post("/api/v1/auth/login", json={"email": "teacher@example.com", "password": "mosaic123"}).status_code == 200


def test_a_right_password_clears_earlier_failures(client):
    register(client, "student")
    for _ in range(9):
        client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "nope-nope"})
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "nope-nope"}).status_code == 401


def test_the_old_refresh_endpoint_is_gone_and_delete_me_removes_the_account(client):
    register(client, "teacher")
    assert client.post("/api/v1/auth/refresh").status_code == 404
    assert client.delete("/api/v1/users/me").status_code == 204
    assert client.post("/api/v1/auth/login", json={"email": "teacher@example.com", "password": "mosaic123"}).status_code == 401


def test_reserved_test_domain_is_accepted_so_the_demo_accounts_work(client):
    assert register(client, "teacher", "teacher@mosaic.test")["email"] == "teacher@mosaic.test"


def test_a_name_of_only_spaces_is_refused_and_names_are_trimmed(client):
    blank = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "mosaic123", "display_name": "   ", "role": "student"})
    assert blank.status_code == 400 and blank.json()["errors"][0]["field"] == "/display_name"
    ok = client.post("/api/v1/auth/register", json={"email": "b@example.com", "password": "mosaic123", "display_name": "  Asha  ", "role": "student"})
    assert ok.json()["display_name"] == "Asha"


def test_a_hash_made_with_weaker_settings_is_upgraded_at_sign_in(client):
    from argon2 import PasswordHasher

    from app.models import User

    register(client, "student")
    weak = PasswordHasher(time_cost=1, memory_cost=8192).hash("mosaic123")
    with client.app.state.sessions() as db:
        db.execute(update(User).values(password_hash=weak))
        db.commit()
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"}).status_code == 200
    with client.app.state.sessions() as db:
        assert db.scalar(select(User.password_hash)) != weak
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"}).status_code == 200
