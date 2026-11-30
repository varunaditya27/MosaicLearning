import uuid

from tests.conftest import make_client, register, wait_for_job

BODY = {"concept_id": "ncert-cls7-science-photosynthesis", "grade": 7, "subject": "science", "output_language": "hi"}


def generate(c, fmt="notes", body=BODY, key=None):
    return c.post(f"/api/v1/generate/{fmt}", json=body, headers={"Idempotency-Key": key or str(uuid.uuid4())})


def test_a_student_gets_private_material_and_no_review(client, ai):
    register(client, "student")
    job = generate(client).json()
    assert job["type"] == "generate" and job["status"] in ("queued", "running", "completed")
    assert wait_for_job(client, job["id"])["status"] == "completed"
    item = client.get(f"/api/v1/jobs/{job['id']}/result").json()["items"][0]
    detail = client.get(f"/api/v1/content/{item['content_id']}").json()
    assert detail["content"]["origin"] == "self_generated" and detail["content"]["title"] == "Photosynthesis"
    assert detail["version"]["material"]["body"]["sections"][0]["heading"] == "What it is"
    assert ai.generate_requests[-1] == ("notes", BODY)
    other = make_client(client)
    register(other, "student", "other@example.com")
    assert other.get(f"/api/v1/content/{item['content_id']}").status_code == 404


def test_a_teachers_material_waits_for_review_and_can_be_revised_through_the_ai_service(client, ai):
    register(client, "teacher")
    job = wait_for_job(client, generate(client, "quiz", BODY | {"question_count": 3}).json()["id"])
    content_id = client.get(f"/api/v1/jobs/{job['id']}/result").json()["items"][0]["content_id"]
    review = next(r for r in client.get("/api/v1/teacher/reviews").json()["items"] if r["content_id"] == content_id)
    assert review["status"] == "pending" and review["title"] == "Quiz: Photosynthesis"

    revision = client.post(f"/api/v1/teacher/reviews/{review['id']}/reject", json={"feedback": "Make it harder."},
                           headers={"Idempotency-Key": str(uuid.uuid4())}).json()
    assert wait_for_job(client, revision["id"])["status"] == "completed"
    fmt, sent = ai.generate_requests[-1]
    assert fmt == "quiz" and sent["revision"]["feedback"] == "Make it harder." and "questions" in sent["revision"]["previous_body"]
    versions = client.get(f"/api/v1/content/{content_id}/versions").json()["items"]
    assert [v["version_number"] for v in versions] == [2, 1]


def test_bad_requests(client):
    register(client, "student")
    assert generate(client, body=BODY | {"output_language": "fr"}).status_code == 400
    assert generate(client, "poem").status_code == 404
    assert client.post("/api/v1/generate/notes", json=BODY).status_code == 400  # no Idempotency-Key
    key = str(uuid.uuid4())
    first = generate(client, key=key).json()
    assert generate(client, key=key).json()["id"] == first["id"]
    assert generate(client, "slides", key=key).status_code == 409


def test_a_deck_from_the_ai_service_gets_a_pdf_drawn_and_kept(client, engine):
    register(client, "student")
    job = wait_for_job(client, generate(client, "slides").json()["id"])
    content_id = client.get(f"/api/v1/jobs/{job['id']}/result").json()["items"][0]["content_id"]
    body = client.get(f"/api/v1/content/{content_id}").json()["version"]["material"]["body"]
    assert body["pdf_url"] == f"/api/v1/content/{content_id}/pdf"
    assert engine.renders[0]["grade"] == 7 and engine.renders[0]["body"]["deck_title"] == "Photosynthesis"
    pdf = client.get(body["pdf_url"])
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
