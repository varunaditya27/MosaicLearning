"""Textbook chapter PDFs for the viewer, with a two-page invented PDF whose pages print 11 and 12."""

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.retrieval.fixture import FixtureRetriever


@pytest.fixture
def client(tmp_path, llm):
    folder = tmp_path / "class7-science"
    folder.mkdir()
    doc = pymupdf.open()
    for number in (11, 12):
        page = doc.new_page()
        page.insert_text((72, 72), "An invented page about leaves.")
        page.insert_text((300, 800), str(number))
    doc.save(folder / "chapter-03.pdf")
    app = create_app(Settings(retriever="fixture", gemini_api_key=None, raw_dir=tmp_path), retriever=FixtureRetriever(), llm=llm)
    with TestClient(app) as c:
        yield c


def test_a_source_reports_its_pages_and_their_printed_numbers(client):
    r = client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch03")
    assert r.json() == {"source_id": "ncert-cls7-science-ch03", "page_count": 2, "first_page": 11}


def test_the_pdf_is_served(client):
    r = client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch03/pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")


@pytest.mark.parametrize("source_id", ["ncert-cls7-science-ch04", "fixture-book-7", "../../etc"])
def test_unknown_or_odd_sources_are_not_found(client, source_id):
    assert client.get(f"/api/v1/curriculum/sources/{source_id}").status_code in (400, 404)
