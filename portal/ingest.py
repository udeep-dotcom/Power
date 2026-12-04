"""Collect headlines + links from outlet RSS feeds.

Legal boundary: we store only the headline, link, time and a short excerpt
(<= EXCERPT_LIMIT chars). We never store or republish full article text.
"""
import html
import logging
import re
import time
import urllib.robotparser
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import requests

from .db import now_iso

log = logging.getLogger(__name__)

USER_AGENT = "NeutralNewsAggregator/0.1 (+headline and link aggregation; respects robots.txt)"
EXCERPT_LIMIT = 300
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_text(raw: str, limit: int | None = None) -> str:
    text = html.unescape(_TAG_RE.sub(" ", raw or ""))
    text = _WS_RE.sub(" ", text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    return text


def _entry_time(entry) -> str:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime.fromtimestamp(time.mktime(t), tz=timezone.utc).replace(microsecond=0).isoformat()
    return now_iso()


def parse_feed(content: bytes | str, source: dict) -> list[dict]:
    """Turn raw feed content into article dicts. Pure function: easy to test."""
    feed = feedparser.parse(content)
    articles = []
    for entry in feed.entries:
        url = entry.get("link")
        title = clean_text(entry.get("title", ""))
        if not url or not title:
            continue
        articles.append({
            "source_id": source["id"],
            "lang": source["lang"],
            "url": url,
            "title": title,
            "excerpt": clean_text(entry.get("summary", ""), EXCERPT_LIMIT),
            "published_at": _entry_time(entry),
        })
    return articles


def robots_allows(url: str, session: requests.Session) -> bool:
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        resp = session.get(robots_url, timeout=15)
    except requests.RequestException:
        return True  # no robots.txt reachable: standard practice is to allow
    if resp.status_code >= 400:
        return True
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(resp.text.splitlines())
    return rp.can_fetch(USER_AGENT, url)


def fetch_source(source: dict, session: requests.Session) -> list[dict]:
    if not robots_allows(source["feed"], session):
        log.warning("robots.txt disallows %s; skipping", source["feed"])
        return []
    resp = session.get(source["feed"], timeout=30)
    resp.raise_for_status()
    return parse_feed(resp.content, source)


def store_articles(conn, articles: list[dict]) -> int:
    fetched = now_iso()
    added = 0
    for a in articles:
        cur = conn.execute(
            "INSERT OR IGNORE INTO articles (source_id, lang, url, title, excerpt, published_at, fetched_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (a["source_id"], a["lang"], a["url"], a["title"], a["excerpt"], a["published_at"], fetched),
        )
        added += cur.rowcount
    conn.commit()
    return added


def ingest_all(conn, sources: list[dict]) -> dict[str, int | str]:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    results: dict[str, int | str] = {}
    for source in sources:
        try:
            results[source["id"]] = store_articles(conn, fetch_source(source, session))
        except Exception as exc:  # one broken feed must not stop the others
            log.error("failed %s: %s", source["id"], exc)
            results[source["id"]] = f"error: {exc}"
    return results
