"""Operations: feed checking, launch readiness check, background worker, backups."""
import json
import logging
import os
import sqlite3
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import feedparser
import requests

from . import db
from .cluster import cluster_new_articles
from .ingest import USER_AGENT, ingest_all
from .sources import CONFIG_DIR, load_site, load_sources

log = logging.getLogger(__name__)
COMMON_FEED_PATHS = ["/feed", "/rss", "/feed/", "/rss.xml", "/feed.xml", "/rss/", "/atom.xml"]


class _FeedLinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and "alternate" in (a.get("rel") or "") and \
                a.get("type") in ("application/rss+xml", "application/atom+xml") and a.get("href"):
            self.links.append(a["href"])


def _try_feed(url: str, session: requests.Session) -> int:
    """Return number of items if url is a working feed, else 0."""
    try:
        resp = session.get(url, timeout=20)
        if resp.status_code != 200:
            return 0
        return len(feedparser.parse(resp.content).entries)
    except requests.RequestException:
        return 0


def check_feeds(update_config: bool = False) -> list[dict]:
    """Test every configured feed; if one fails, look for the real feed on the outlet's homepage."""
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    path = os.path.join(CONFIG_DIR, "sources.json")
    with open(path, encoding="utf-8") as fh:
        config = json.load(fh)
    report = []
    for src in config["sources"]:
        n = _try_feed(src["feed"], session)
        found, note = (src["feed"], f"{n} items") if n else (None, "configured URL failed")
        if not found:
            parts = urlparse(src["feed"])
            home = f"{parts.scheme}://{parts.netloc}"
            candidates = []
            try:
                parser = _FeedLinkParser()
                parser.feed(session.get(home, timeout=20).text)
                candidates += [urljoin(home, h) for h in parser.links]
            except requests.RequestException as exc:
                note = f"homepage unreachable: {exc.__class__.__name__}"
            candidates += [home + p for p in COMMON_FEED_PATHS]
            for cand in dict.fromkeys(candidates):
                n = _try_feed(cand, session)
                if n:
                    found, note = cand, f"discovered, {n} items"
                    break
        if update_config and found:
            src["feed"], src["verified"] = found, True
        report.append({"id": src["id"], "feed": found, "ok": bool(found), "note": note})
    if update_config:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    return report


def launch_check() -> list[tuple[bool, str]]:
    """Everything that must be true before going public. Returns (ok, message) pairs."""
    site = load_site()
    sources = load_sources()
    editors_set = bool(os.environ.get("EDITORS") or os.environ.get("EDITOR_PASSWORD"))
    has_claude = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
    verified = sum(1 for s in sources if s["verified"])
    langs = {s["lang"] for s in sources if s["verified"]}
    charter = open(os.path.join(CONFIG_DIR, "..", "docs", "EDITORIAL_CHARTER.md"), encoding="utf-8").read()
    return [
        ("[" not in site["name_en"] and "[" not in site["name_ne"], "Portal name set in config/site.json"),
        ("example.com" not in site["base_url"], "Real domain set (base_url in config/site.json or PORTAL_BASE_URL)"),
        ("example.com" not in site["contact_email"], "Real contact email set in config/site.json"),
        (len(os.environ.get("SECRET_KEY", "")) >= 32, "SECRET_KEY set (at least 32 characters)"),
        (editors_set, "Editor accounts set (EDITORS)"),
        (has_claude, "Claude API key set (ANTHROPIC_API_KEY)"),
        (verified >= 5, f"At least 5 verified feeds (now {verified}); run: python -m portal check-feeds --save"),
        (langs == {"ne", "en"}, "Verified feeds in both Nepali and English"),
        ("[PORTAL NAME]" not in charter and "[Full legal names" not in charter,
         "Editorial charter placeholders filled in (docs/EDITORIAL_CHARTER.md and .ne.md)"),
        (not all(s["about_en"].startswith("Ownership and editorial leaning: to be") for s in sources),
         "Outlet ownership/leaning notes written (about_en / about_ne in config/sources.json)"),
    ]


def backup(conn, backup_dir: str, keep: int = 14) -> str:
    os.makedirs(backup_dir, exist_ok=True)
    target = os.path.join(backup_dir, f"portal-{datetime.now(timezone.utc):%Y%m%d}.db")
    dest = sqlite3.connect(target)
    conn.backup(dest)
    dest.close()
    for old in sorted(f for f in os.listdir(backup_dir) if f.startswith("portal-"))[:-keep]:
        os.remove(os.path.join(backup_dir, old))
    return target


def worker(interval_minutes: int = 15) -> None:
    """Run ingest -> cluster -> summarize forever, plus a daily backup."""
    import anthropic

    from .summarize import summarize_pending

    client = anthropic.Anthropic()
    auto = os.environ.get("AUTO_PUBLISH", "false").lower() == "true"
    only_verified = os.environ.get("ONLY_VERIFIED", "true").lower() == "true"
    backup_dir = os.environ.get("BACKUP_DIR", os.path.join(os.path.dirname(os.path.abspath(db.DB_PATH)), "backups"))
    last_backup_day = None
    while True:
        started = time.monotonic()
        try:
            conn = db.connect()
            sources = [s for s in load_sources() if s["verified"] or not only_verified]
            log.info("ingest %s", ingest_all(conn, sources))
            log.info("clustered %s", cluster_new_articles(conn))
            log.info("summaries %s", summarize_pending(conn, client, auto_publish=auto))
            today = datetime.now(timezone.utc).date()
            if today != last_backup_day:
                log.info("backup %s", backup(conn, backup_dir))
                last_backup_day = today
            conn.close()
        except Exception:
            log.exception("worker cycle failed; will retry next cycle")
        time.sleep(max(60, interval_minutes * 60 - (time.monotonic() - started)))
