from fastapi.testclient import TestClient

from tests.conftest import register


def test_register_sets_httponly_cookies_and_me_works(client):
    user = register(client, "teacher")
    assert "password" not in user and user["id"].startswith("usr_")
    cookies = client.post("/api/v1/auth/login", json={"email": "teacher@example.com", "password": "mosaic123"}).headers.get_list("set-cookie")
    assert any(c.startswith("mosaic_session=") and "HttpOnly" in c for c in cookies)
    assert any(c.startswith("mosaic_refresh=") and "Path=/api/v1/auth/refresh" in c and "SameSite=strict" in c for c in cookies)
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


def test_logout_revokes_copied_cookies_on_every_device(client):
    register(client, "student")
    copied = {c.name: c.value for c in client.cookies.jar}  # what someone who copied the cookies would hold
    assert client.post("/api/v1/auth/logout").status_code == 204
    other = TestClient(client.app, headers={"X-Requested-With": "mosaic"}, cookies=copied)
    assert other.get("/api/v1/users/me").status_code == 401
    assert other.post("/api/v1/auth/refresh").status_code == 401
    client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "mosaic123"})
    assert client.get("/api/v1/users/me").status_code == 200  # signing in again gives working cookies


def test_refresh_issues_new_cookies_and_delete_me_removes_the_account(client):
    register(client, "teacher")
    assert client.post("/api/v1/auth/refresh").status_code == 204
    assert client.delete("/api/v1/users/me").status_code == 204
    assert client.post("/api/v1/auth/login", json={"email": "teacher@example.com", "password": "mosaic123"}).status_code == 401


def test_reserved_test_domain_is_accepted_so_the_demo_accounts_work(client):
    assert register(client, "teacher", "teacher@mosaic.test")["email"] == "teacher@mosaic.test"


def test_a_name_of_only_spaces_is_refused_and_names_are_trimmed(client):
    blank = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "mosaic123", "display_name": "   ", "role": "student"})
    assert blank.status_code == 400 and blank.json()["errors"][0]["field"] == "/display_name"
    ok = client.post("/api/v1/auth/register", json={"email": "b@example.com", "password": "mosaic123", "display_name": "  Asha  ", "role": "student"})
    assert ok.json()["display_name"] == "Asha"
