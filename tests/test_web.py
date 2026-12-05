import base64

import pytest

from portal import db
from portal.demo import load_demo
from portal.web import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    load_demo(db.connect(path))
    monkeypatch.setenv("EDITORS", "editor:secret,ram:other")
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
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


def csrf_token(client):
    import re
    page = client.get("/admin", headers=auth()).get_data(as_text=True)
    return re.search(r'name="csrf" value="([0-9a-f]+)"', page).group(1)


def test_admin_post_without_csrf_is_rejected(client):
    r = client.post("/admin/story/1", data={"action": "correct", "correction": "x"}, headers=auth())
    assert r.status_code == 403


def test_correction_is_public(client):
    token = csrf_token(client)
    r = client.post("/admin/story/1", data={"action": "correct", "correction": "Fixed the date", "csrf": token},
                    headers=auth())
    assert r.status_code == 302
    assert "Fixed the date" in client.get("/corrections").get_data(as_text=True)
    assert "Fixed the date" in client.get("/story/1").get_data(as_text=True)


def test_standards_page_both_languages(client):
    assert "सम्पादकीय बडापत्र" in client.get("/standards").get_data(as_text=True)
    assert "Editorial Charter" in client.get("/standards?lang=en").get_data(as_text=True)


def test_multiple_editors_and_csrf_is_per_editor(client):
    import re
    page = client.get("/admin", headers={"Authorization": "Basic " + base64.b64encode(b"ram:other").decode()})
    assert "signed in as ram" in page.get_data(as_text=True)
    ram_token = re.search(r'name="csrf" value="([0-9a-f]+)"', page.get_data(as_text=True)).group(1)
    assert ram_token != csrf_token(client)


def test_unpublish(client):
    token = csrf_token(client)
    client.post("/admin/story/1", data={"action": "unpublish", "csrf": token}, headers=auth())
    assert client.get("/story/1").status_code == 404


def test_submission_rate_limit_and_honeypot(client):
    from portal.web import SUBMISSIONS_PER_HOUR
    for _ in range(SUBMISSIONS_PER_HOUR):
        assert client.post("/submit", data={"title": "t", "body": "b"}).status_code == 200
    assert client.post("/submit", data={"title": "t", "body": "b"}).status_code == 429
    # honeypot: bot submission silently accepted but not stored
    before = client.get("/admin", headers=auth()).get_data(as_text=True).count("<strong>bot</strong>")
    client.post("/submit", data={"title": "bot", "body": "spam", "website": "http://spam"})
    assert client.get("/admin", headers=auth()).get_data(as_text=True).count("<strong>bot</strong>") == before


def test_ip_is_not_stored(client, tmp_path):
    client.post("/submit", data={"title": "t", "body": "b"}, environ_base={"REMOTE_ADDR": "203.0.113.9"})
    from portal import db as _db
    conn = _db.connect(str(tmp_path / "t.db"))
    row = conn.execute("SELECT * FROM submissions").fetchone()
    assert "203.0.113.9" not in " ".join(str(v) for v in tuple(row))


def test_security_headers_and_seo(client):
    r = client.get("/")
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert 'property="og:title"' in r.get_data(as_text=True)
    assert "Disallow: /admin" in client.get("/robots.txt").get_data(as_text=True)
    sm = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/story/1" in sm and "/story/2" in sm
    assert client.get("/healthz").get_json() == {"status": "ok"}
    assert client.get("/nope").status_code == 404


def test_sources_page(client):
    assert "Kathmandu Post" in client.get("/sources?lang=en").get_data(as_text=True)


def test_nepal_time_shown(client):
    assert "NPT" in client.get("/story/1").get_data(as_text=True)


def test_editor_can_edit_and_remove_points(client):
    token = csrf_token(client)
    client.post("/admin/story/2", data={"action": "unpublish", "csrf": token}, headers=auth())
    page = client.get("/admin", headers=auth()).get_data(as_text=True)
    assert 'name="bullet_0_en"' in page
    r = client.post("/admin/story/2", headers=auth(), data={
        "action": "publish", "csrf": token,
        "bullet_0_ne": "सम्पादित बुँदा", "bullet_0_en": "Edited point",
        "bullet_1_ne": "", "bullet_1_en": "",
    })
    assert r.status_code == 302
    story = client.get("/story/2?lang=en").get_data(as_text=True)
    assert "Edited point" in story
    assert "The new rules make an environmental study mandatory" not in story  # removed
    assert "According to crusher operators" in story  # untouched point kept
