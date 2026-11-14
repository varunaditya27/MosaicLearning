from tests.conftest import make_client, register

CLASS = {"name": "Class 7A", "grade": 7, "subject": "science"}


def test_teacher_creates_class_and_student_joins_with_lowercase_code(client):
    teacher = register(client, "teacher")
    created = client.post("/api/v1/classes", json=CLASS)
    assert created.status_code == 201
    cls = created.json()
    assert cls["owner_id"] == teacher["id"] and cls["member_count"] == 0 and len(cls["join_code"]) == 6
    assert not set("01OI") & set(cls["join_code"])

    student = make_client(client)
    register(student, "student")
    joined = student.post("/api/v1/classes/join", json={"code": cls["join_code"].lower()})
    assert joined.status_code == 200 and joined.json()["member_count"] == 1
    assert "join_code" not in joined.json()
    assert student.post("/api/v1/classes/join", json={"code": cls["join_code"]}).json()["member_count"] == 1
    assert [c["id"] for c in student.get("/api/v1/classes").json()["items"]] == [cls["id"]]
    assert client.get("/api/v1/classes").json()["items"][0]["join_code"] == cls["join_code"]


def test_roles_are_enforced(client):
    register(client, "student")
    assert client.post("/api/v1/classes", json=CLASS).status_code == 403
    teacher = make_client(client)
    register(teacher, "teacher")
    assert teacher.post("/api/v1/classes/join", json={"code": "K7M2QX"}).status_code == 403


def test_unknown_code_is_404_and_rotating_stops_the_old_code(client):
    register(client, "teacher")
    cls = client.post("/api/v1/classes", json=CLASS).json()
    student = make_client(client)
    register(student, "student")
    assert student.post("/api/v1/classes/join", json={"code": "ZZZZZZ"}).status_code == 404
    new = client.post(f"/api/v1/classes/{cls['id']}/rotate-code").json()["join_code"]
    assert new != cls["join_code"]
    assert student.post("/api/v1/classes/join", json={"code": cls["join_code"]}).status_code == 404
    assert student.post("/api/v1/classes/join", json={"code": new}).status_code == 200


def test_members_listing_is_owner_only_and_a_student_can_leave_but_not_remove_others(client):
    register(client, "teacher")
    cls = client.post("/api/v1/classes", json=CLASS).json()
    a, b = make_client(client), make_client(client)
    ua = register(a, "student", "a@example.com")
    ub = register(b, "student", "b@example.com")
    for s in (a, b):
        s.post("/api/v1/classes/join", json={"code": cls["join_code"]})
    members = client.get(f"/api/v1/classes/{cls['id']}/members").json()
    assert {m["user_id"] for m in members["items"]} == {ua["id"], ub["id"]} and members["next_cursor"] is None
    assert a.get(f"/api/v1/classes/{cls['id']}/members").status_code == 403
    assert a.delete(f"/api/v1/classes/{cls['id']}/members/{ub['id']}").status_code == 403
    assert a.delete(f"/api/v1/classes/{cls['id']}/members/{ua['id']}").status_code == 204
    assert client.delete(f"/api/v1/classes/{cls['id']}/members/{ub['id']}").status_code == 204
    assert client.get("/api/v1/classes").json()["items"][0]["member_count"] == 0


def test_pagination_walks_every_class_once(client):
    register(client, "teacher")
    ids = [client.post("/api/v1/classes", json={**CLASS, "name": f"C{i}"}).json()["id"] for i in range(5)]
    seen, cursor = [], None
    while True:
        page = client.get("/api/v1/classes", params={"limit": 2, **({"cursor": cursor} if cursor else {})}).json()
        seen += [c["id"] for c in page["items"]]
        cursor = page["next_cursor"]
        if not cursor:
            break
    assert seen == sorted(ids, reverse=True)
    assert client.get("/api/v1/classes", params={"limit": 500}).status_code == 400
    assert client.get("/api/v1/classes", params={"cursor": "!!"}).status_code == 400
