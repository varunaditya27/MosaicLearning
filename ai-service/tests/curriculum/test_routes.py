from __future__ import annotations


def test_subjects(client):
    assert client.get("/api/v1/curriculum/subjects").json() == {"items": [{"id": "science", "name": "Science", "grades": [6, 7]}]}
    assert client.get("/api/v1/curriculum/subjects?grade=9").json() == {"items": []}


def test_browse(client):
    body = client.get("/api/v1/curriculum/browse?grade=7&subject=science").json()
    assert body["subject"] == {"id": "science", "name": "Science"}
    assert [c["id"] for c in body["chapters"][0]["topics"][0]["concepts"]][0] == "ncert-cls7-science-photosynthesis"


def test_browse_unknown_subject_is_404(client):
    r = client.get("/api/v1/curriculum/browse?grade=7&subject=history")
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    assert r.headers["content-type"] == "application/problem+json"


def test_bad_grade_is_400_not_422(client):
    r = client.get("/api/v1/curriculum/browse?grade=13&subject=science")
    assert r.status_code == 400 and r.json()["code"] == "validation_failed"


def test_search_sorted_and_bounded(client):
    items = client.get("/api/v1/curriculum/search?q=photosynthesis&limit=1").json()["items"]
    assert len(items) == 1 and items[0]["concept"]["id"] == "ncert-cls7-science-photosynthesis"
    assert client.get("/api/v1/curriculum/search?q=cricket").json() == {"items": []}


def test_context_and_grade_filter(client):
    body = client.get("/api/v1/curriculum/context/ncert-cls7-science-photosynthesis").json()
    assert [p["id"] for p in body["prerequisites"]] == ["ncert-cls7-science-autotrophic-nutrition"]
    assert body["position"]["chapter"]["id"] == "nutrition-in-plants"
    assert "definition" not in body["cross_subject_concepts"][0]  # absent, not null
    assert client.get("/api/v1/curriculum/context/ncert-cls7-science-photosynthesis?grade=6").json()["prerequisites"] == []


def test_context_unknown_is_404(client):
    assert client.get("/api/v1/curriculum/context/no-such-concept").status_code == 404
