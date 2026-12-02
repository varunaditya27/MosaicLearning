import uuid

from tests.conftest import SOURCE, make_client, register, wait_for_job


def upload(c, name="plants.mp3", key=None, **form):
    data = {"model": "english", "language": "en", "title": "Plants"} | form
    return c.post("/api/v1/lectures/upload", data=data, files={"audio": (name, b"ID3 fake audio", "audio/mpeg")},
                  headers={"Idempotency-Key": key or str(uuid.uuid4())})


def test_a_teacher_sees_only_their_own_lectures(client, engine):
    register(client, "teacher")
    lecture = upload(client).json()
    assert lecture["id"] == "lec_0001" and lecture["status"] == "transcribed"
    other = make_client(client)
    register(other, "teacher", "other@example.com")
    upload(other)
    assert [l["id"] for l in client.get("/api/v1/lectures").json()["items"]] == ["lec_0001"]
    assert [l["id"] for l in other.get("/api/v1/lectures").json()["items"]] == ["lec_0002"]
    assert other.get("/api/v1/lectures/lec_0001").status_code == 404
    assert other.get("/api/v1/lectures/lec_0001/transcript").status_code == 404
    assert other.delete("/api/v1/lectures/lec_0001").status_code == 404


def test_every_engine_call_says_which_teacher_it_is_for(client, engine):
    register(client, "teacher")
    teacher_id = client.get("/api/v1/users/me").json()["id"]
    lecture_id = upload(client).json()["id"]
    client.get("/api/v1/lectures")
    client.get(f"/api/v1/lectures/{lecture_id}/transcript")
    assert engine.callers and set(engine.callers) == {teacher_id}


def test_the_same_key_does_not_store_a_lecture_twice(client, engine):
    register(client, "teacher")
    key = str(uuid.uuid4())
    assert upload(client, key=key).json()["id"] == upload(client, key=key).json()["id"] == "lec_0001"
    assert len(engine.lectures) == 1


def test_upload_checks_and_engine_problems_pass_through(client):
    register(client, "teacher")
    assert upload(client, model="indic").status_code == 400  # indic needs hi, kn, te or ta
    assert upload(client, engine="indic-whisper").status_code == 400  # an engine is for indic only
    r = upload(client, name="bad.txt")
    assert r.status_code == 415 and r.json()["code"] == "unsupported_media_type"
    student = make_client(client)
    register(student, "student")
    assert upload(student).status_code == 403


def test_transcript_edit_and_delete(client, engine):
    register(client, "teacher")
    lecture_id = upload(client).json()["id"]
    assert client.get(f"/api/v1/lectures/{lecture_id}/transcript").json()["effective_text"].startswith("An invented")
    assert client.put(f"/api/v1/lectures/{lecture_id}/transcript", json={"text": "Edited."}).json()["effective_text"] == "Edited."
    assert client.put(f"/api/v1/lectures/{lecture_id}/transcript", json={"text": "x", "extra": 1}).status_code == 400
    assert client.delete(f"/api/v1/lectures/{lecture_id}").status_code == 204
    assert client.get("/api/v1/lectures").json()["items"] == [] and lecture_id not in engine.lectures


def test_process_makes_pending_reviews_linked_to_the_lecture(client, ai):
    register(client, "teacher")
    cls = client.post("/api/v1/classes", json={"name": "7A", "grade": 7, "subject": "science"}).json()
    lecture_id = upload(client).json()["id"]
    body = {"class_id": cls["id"], "output_language": "hi", "formats": ["notes", "quiz"]}
    job = client.post(f"/api/v1/lectures/{lecture_id}/process", json=body, headers={"Idempotency-Key": str(uuid.uuid4())}).json()
    assert job["type"] == "lecture_materials" and job["lecture_id"] == lecture_id
    assert wait_for_job(client, job["id"])["status"] == "completed"
    kind, sent = ai.generate_requests[-1]
    assert kind == "lecture-materials" and sent["transcript_text"] == "An invented lecture about plants."
    assert (sent["grade"], sent["subject"], sent["output_language"], sent["formats"]) == (7, "science", "hi", ["notes", "quiz"])
    reviews = client.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]
    assert sorted(r["format"] for r in reviews) == ["notes", "quiz"] and all(r["lecture_id"] == lecture_id for r in reviews)
    bad = {**body, "formats": ["notes", "notes"]}
    assert client.post(f"/api/v1/lectures/{lecture_id}/process", json=bad, headers={"Idempotency-Key": str(uuid.uuid4())}).status_code == 400


def test_studio_results_sent_to_review_are_linked_to_their_lecture(client, engine):
    register(client, "teacher")
    lecture_id = upload(client).json()["id"]
    from app.seed import NOTES, material
    engine.add_job("studio1", [material("notes", NOTES)], request=SOURCE)
    engine.lectures[lecture_id]["generation_job_id"] = "studio1"
    items = client.post("/api/v1/teacher/submissions", json={"job_id": "studio1"}).json()["items"]
    assert items[0]["lecture_id"] == lecture_id
