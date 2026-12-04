import base64

import pytest

from portal import db
from portal.demo import load_demo
from portal.web import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    load_demo(db.connect(path))
    monkeypatch.setenv("EDITOR_PASSWORD", "secret")
    app = create_app(path)
    app.testing = True
    return app.test_client()


def auth(pw="secret"):
    return {"Authorization": "Basic " + base64.b64encode(f"editor:{pw}".encode()).decode()}


def test_home_nepali_and_english(client):
    ne = client.get("/").get_data(as_text=True)
    en = client.get("/?lang=en").get_data(as_text=True)
    assert "भुक्तानी विवादका कारण" in ne
    assert "Road widening halted" in en


def test_story_shows_disclosure_for_owner_interest(client):
    page = client.get("/story/2?lang=en").get_data(as_text=True)
    assert "Disclosure" in page
    assert "Demo Outlet B" in page


def test_unpublished_story_is_404(client):
    assert client.get("/story/999").status_code == 404


def test_submission_flow(client):
    assert client.post("/submit", data={"title": "", "body": ""}).status_code == 400
    assert "धन्यवाद" in client.post("/submit", data={"title": "x", "body": "y"}).get_data(as_text=True)
    assert "x" in client.get("/admin", headers=auth()).get_data(as_text=True)


def test_admin_requires_password(client):
    assert client.get("/admin").status_code == 401
    assert client.get("/admin", headers=auth("wrong")).status_code == 401


def test_correction_is_public(client):
    client.post("/admin/story/1", data={"action": "correct", "correction": "Fixed the date"}, headers=auth())
    assert "Fixed the date" in client.get("/corrections").get_data(as_text=True)
    assert "Fixed the date" in client.get("/story/1").get_data(as_text=True)


def test_standards_page_both_languages(client):
    assert "सम्पादकीय बडापत्र" in client.get("/standards").get_data(as_text=True)
    assert "Editorial Charter" in client.get("/standards?lang=en").get_data(as_text=True)
