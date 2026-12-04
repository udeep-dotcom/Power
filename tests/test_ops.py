import os

from portal import db
from portal.ops import _FeedLinkParser, backup, launch_check


def test_feed_link_discovery():
    p = _FeedLinkParser()
    p.feed('<html><head><link rel="alternate" type="application/rss+xml" href="/rss.xml">'
           '<link rel="stylesheet" href="/x.css"></head></html>')
    assert p.links == ["/rss.xml"]


def test_launch_check_flags_placeholders(monkeypatch):
    for k in ("SECRET_KEY", "EDITORS", "EDITOR_PASSWORD", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    results = launch_check()
    assert not any(ok for ok, msg in results if "Portal name" in msg)
    assert not any(ok for ok, msg in results if "SECRET_KEY" in msg)


def test_backup_rotation(tmp_path):
    conn = db.connect(str(tmp_path / "p.db"))
    d = tmp_path / "b"
    for day in ("20260101", "20260102", "20260103"):
        (d).mkdir(exist_ok=True)
        (d / f"portal-{day}.db").write_bytes(b"")
    target = backup(conn, str(d), keep=2)
    assert os.path.exists(target)
    assert len(os.listdir(d)) == 2
