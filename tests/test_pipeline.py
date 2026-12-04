import json
import os
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from portal import db
from portal.cluster import cluster_new_articles
from portal.ingest import EXCERPT_LIMIT, parse_feed, store_articles
from portal.summarize import summarize_pending, validate

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample_feed.xml")


@pytest.fixture
def conn():
    c = db.connect(":memory:")
    yield c
    c.close()


def add(conn, source, title, excerpt="", lang="ne"):
    store_articles(conn, [{
        "source_id": source, "lang": lang, "url": f"https://example.org/{source}/{abs(hash(title))}",
        "title": title, "excerpt": excerpt,
        "published_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }])


def test_parse_feed_strips_html_and_skips_bad_items():
    with open(FIXTURE, "rb") as f:
        arts = parse_feed(f.read(), {"id": "x", "lang": "ne"})
    assert len(arts) == 1
    assert arts[0]["title"] == "काठमाडौंमा भारी वर्षा"
    assert "<p>" not in arts[0]["excerpt"]
    assert arts[0]["published_at"].startswith("2026-12-04")


def test_excerpt_is_truncated():
    long = "<rss><channel><item><title>t</title><link>https://e.org/1</link><description>" + ("शब्द " * 200) + "</description></item></channel></rss>"
    arts = parse_feed(long, {"id": "x", "lang": "ne"})
    assert len(arts[0]["excerpt"]) <= EXCERPT_LIMIT + 1


def test_duplicate_urls_ignored(conn):
    a = {"source_id": "x", "lang": "ne", "url": "https://e.org/1", "title": "t", "excerpt": "", "published_at": db.now_iso()}
    assert store_articles(conn, [a, a]) == 1


def test_clustering_groups_same_event_and_separates_others(conn):
    add(conn, "a", "मेलम्ची खानेपानी आयोजनाको सुरुङमा फेरि पहिरो", "मेलम्ची आयोजनाको सुरुङ क्षेत्रमा पहिरो खसेको छ।")
    add(conn, "b", "मेलम्ची खानेपानी सुरुङमा पहिरो, आपूर्ति अवरुद्ध", "मेलम्ची सुरुङमा पहिरोले पानी आपूर्ति रोकियो।")
    add(conn, "c", "राष्ट्रिय क्रिकेट टोलीले शृंखला जित्यो", "नेपालले अन्तिम खेल जित्दै शृंखला आफ्नो बनायो।")
    add(conn, "d", "Melamchi tunnel hit by landslide", "A landslide hit the Melamchi tunnel.", lang="en")
    assert cluster_new_articles(conn) == 4
    rows = {r["source_id"]: r["story_id"] for r in conn.execute("SELECT source_id, story_id FROM articles")}
    assert rows["a"] == rows["b"]
    assert rows["c"] != rows["a"]
    assert rows["d"] != rows["a"]  # v1: no cross-language clustering


def _articles(conn):
    return conn.execute("SELECT * FROM articles").fetchall()


def test_validate_drops_unattributed_and_downgrades_single_source(conn):
    add(conn, "a", "x one")
    add(conn, "b", "x two")
    arts = _articles(conn)
    summary = {
        "headline_ne": "h", "headline_en": "h", "disagreements": [], "sensitive": False, "sensitive_reason": "",
        "bullets": [
            {"text_ne": "1", "text_en": "invented", "type": "established", "sources": ["not_in_cluster"]},
            {"text_ne": "2", "text_en": "single", "type": "established", "sources": ["a"]},
            {"text_ne": "3", "text_en": "both", "type": "established", "sources": ["a", "b"]},
        ],
        "headline_ratings": [{"article_id": arts[0]["id"], "score": 9, "reason_en": "", "reason_ne": ""},
                             {"article_id": 99999, "score": 1, "reason_en": "", "reason_ne": ""}],
    }
    out = validate(summary, arts)
    assert [b["text_en"] for b in out["bullets"]] == ["single", "both"]
    assert out["bullets"][0]["type"] == "claim"
    assert out["bullets"][1]["type"] == "established"
    assert out["headline_ratings"] == [{"article_id": arts[0]["id"], "score": 3, "reason_en": "", "reason_ne": ""}]


class FakeClient:
    def __init__(self, payload=None, stop_reason="end_turn"):
        self.payload, self.stop_reason, self.calls = payload, stop_reason, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            stop_reason=self.stop_reason, stop_details=SimpleNamespace(category="test"),
            content=[SimpleNamespace(type="text", text=json.dumps(self.payload or {}))],
        )


def _payload(sources, sensitive=False):
    return {
        "headline_ne": "शीर्षक", "headline_en": "Headline", "disagreements": [], "headline_ratings": [],
        "bullets": [{"text_ne": "क", "text_en": "a", "type": "established", "sources": sources}],
        "sensitive": sensitive, "sensitive_reason": "model says so" if sensitive else "",
    }


def test_single_outlet_stories_are_not_summarized(conn):
    add(conn, "a", "only one outlet story")
    cluster_new_articles(conn)
    client = FakeClient(_payload(["a"]))
    assert summarize_pending(conn, client) == {}
    assert client.calls == []


def test_summary_goes_to_review_by_default(conn):
    add(conn, "a", "बजेट अधिवेशन सुरु भयो आज")
    add(conn, "b", "बजेट अधिवेशन आजदेखि सुरु भयो")
    cluster_new_articles(conn)
    client = FakeClient(_payload(["a", "b"]))
    assert list(summarize_pending(conn, client).values()) == ["needs_review"]
    assert client.calls[0]["fallbacks"] == "default"


def test_auto_publish_blocked_for_owner_interest(conn):
    add(conn, "a", "खानी उत्खनन नीति परिवर्तन")
    add(conn, "b", "खानी उत्खनन नीतिमा परिवर्तन")
    cluster_new_articles(conn)
    assert list(summarize_pending(conn, FakeClient(_payload(["a", "b"])), auto_publish=True).values()) == ["needs_review"]
    row = conn.execute("SELECT * FROM stories").fetchone()
    assert row["owner_interest"] == 1 and row["sensitive"] == 1


def test_auto_publish_allowed_for_plain_story(conn):
    add(conn, "a", "हिमाली क्षेत्रमा हिमपात सुरु")
    add(conn, "b", "हिमाली क्षेत्रमा हिमपात सुरु भयो")
    cluster_new_articles(conn)
    assert list(summarize_pending(conn, FakeClient(_payload(["a", "b"])), auto_publish=True).values()) == ["published"]


def test_refusal_routes_to_editor(conn):
    add(conn, "a", "सहर सफाइ अभियान सुरु")
    add(conn, "b", "सहर सफाइ अभियान सुरु भयो")
    cluster_new_articles(conn)
    assert list(summarize_pending(conn, FakeClient(stop_reason="refusal")).values()) == ["needs_review"]


def test_normalize_keeps_devanagari_vowel_signs():
    from portal.cluster import normalize
    assert normalize("सुरुङमा, पहिरो।") == " सुरुङमा पहिरो "
