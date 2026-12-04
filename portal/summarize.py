"""Draft a neutral, bilingual, source-attributed summary for each story using Claude.

Guardrails (see docs/EDITORIAL_CHARTER.md section 7):
- The model sees ONLY the stored headlines and short excerpts.
- It must attribute every bullet to outlets in the cluster; bullets citing
  any other outlet are dropped here in code, not trusted to the prompt.
- Sensitive stories and owner-interest stories always go to the editor.
"""
import json
import logging
import os

from .db import now_iso
from .sources import load_keywords, sources_by_id

log = logging.getLogger(__name__)

MODEL = os.environ.get("PORTAL_MODEL", "claude-opus-5-5")
MIN_OUTLETS = 2

SYSTEM_PROMPT = """You are the summary desk of a Nepali news portal whose promise to readers is strict neutrality.
You receive headlines and short excerpts from several outlets that all describe one event.

Rules:
1. Use ONLY information in the provided headlines and excerpts. Never add background, numbers, names or context from your own knowledge.
2. Write a plain, factual headline in Nepali and in English: who did what, where. No questions, no adjectives that judge, no exaggeration.
3. Write 3 to 5 short bullets in both Nepali and English. For each bullet list the outlet ids that reported it.
4. Mark a bullet "established" only if two or more outlets report it consistently and it is presented as fact rather than as someone's statement. Otherwise mark it "claim" and write it with attribution ("according to X", "X said").
5. If outlets disagree (numbers, who is responsible, what happened), list each disagreement plainly in "disagreements".
6. Rate each original headline for sensationalism from 0 (plain) to 3 (clickbait or misleading) with a one-sentence reason. Judge the wording, not the topic.
7. Set "sensitive" to true for: elections, caste or communal tension, deaths or violence, accusations against named private individuals, sexual violence, or minors. Explain why in "sensitive_reason".
8. Write natural, standard Nepali in Devanagari, not a word-for-word translation of the English.
"""

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["headline_ne", "headline_en", "bullets", "disagreements", "headline_ratings", "sensitive", "sensitive_reason"],
    "properties": {
        "headline_ne": {"type": "string"},
        "headline_en": {"type": "string"},
        "bullets": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text_ne", "text_en", "type", "sources"],
                "properties": {
                    "text_ne": {"type": "string"},
                    "text_en": {"type": "string"},
                    "type": {"type": "string", "enum": ["established", "claim"]},
                    "sources": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "disagreements": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text_ne", "text_en"],
                "properties": {"text_ne": {"type": "string"}, "text_en": {"type": "string"}},
            },
        },
        "headline_ratings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["article_id", "score", "reason_en", "reason_ne"],
                "properties": {
                    "article_id": {"type": "integer"},
                    "score": {"type": "integer"},
                    "reason_en": {"type": "string"},
                    "reason_ne": {"type": "string"},
                },
            },
        },
        "sensitive": {"type": "boolean"},
        "sensitive_reason": {"type": "string"},
    },
}


class SummaryRefused(Exception):
    pass


def build_prompt(articles: list, sources: dict) -> str:
    lines = ["Articles about one event:\n"]
    for a in articles:
        outlet = sources.get(a["source_id"], {}).get("name", a["source_id"])
        lines.append(
            f"- article_id: {a['id']}\n  outlet_id: {a['source_id']} ({outlet})\n"
            f"  headline: {a['title']}\n  excerpt: {a['excerpt'] or '(none)'}\n"
        )
    return "\n".join(lines)


def call_claude(client, prompt: str) -> dict:
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM_PROMPT,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason == "refusal":
        raise SummaryRefused(getattr(response.stop_details, "category", None) or "refusal")
    if response.stop_reason == "max_tokens":
        raise ValueError("summary truncated (max_tokens)")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def validate(summary: dict, articles: list) -> dict:
    """Enforce guardrails in code. Never trust the prompt alone."""
    allowed_sources = {a["source_id"] for a in articles}
    allowed_ids = {a["id"] for a in articles}
    bullets = []
    for b in summary["bullets"]:
        srcs = [s for s in b["sources"] if s in allowed_sources]
        if not srcs:
            log.warning("dropping unattributed bullet: %s", b["text_en"])
            continue
        if b["type"] == "established" and len(set(srcs)) < 2:
            b["type"] = "claim"  # single-outlet facts are never 'established'
        b["sources"] = srcs
        bullets.append(b)
    if not bullets:
        raise ValueError("no attributable bullets")
    summary["bullets"] = bullets[:5]
    summary["headline_ratings"] = [
        {**r, "score": max(0, min(3, int(r["score"])))}
        for r in summary["headline_ratings"] if r["article_id"] in allowed_ids
    ]
    return summary


def keyword_flags(articles: list, keywords: dict) -> tuple[list[str], bool]:
    text = " ".join(f"{a['title']} {a['excerpt']}" for a in articles).lower()
    hits = [k for k in keywords["sensitive"] if k.lower() in text]
    owner = any(k.lower() in text for k in keywords["owner_interest"])
    return hits, owner


def stories_needing_summary(conn) -> list:
    return conn.execute(
        """SELECT s.id, COUNT(DISTINCT a.source_id) AS outlets, COUNT(a.id) AS n
           FROM stories s JOIN articles a ON a.story_id = s.id
           WHERE s.status != 'rejected'
           GROUP BY s.id
           HAVING outlets >= ? AND n > s.summarized_article_count""",
        (MIN_OUTLETS,),
    ).fetchall()


def summarize_story(conn, client, story_id: int, auto_publish: bool = False) -> str:
    articles = conn.execute("SELECT * FROM articles WHERE story_id = ? ORDER BY published_at", (story_id,)).fetchall()
    hits, owner = keyword_flags(articles, load_keywords())
    try:
        summary = validate(call_claude(client, build_prompt(articles, sources_by_id())), articles)
    except SummaryRefused as exc:
        conn.execute(
            "UPDATE stories SET status='needs_review', sensitive=1, sensitive_reason=?, updated_at=? WHERE id=?",
            (f"model declined to summarize ({exc}); editor must write manually", now_iso(), story_id),
        )
        conn.commit()
        return "needs_review"

    reasons = []
    if summary["sensitive"]:
        reasons.append(summary["sensitive_reason"])
    if hits:
        reasons.append("keywords: " + ", ".join(hits))
    if owner:
        reasons.append("owner business interest (disclosure note required)")
    sensitive = bool(reasons)
    status = "published" if (auto_publish and not sensitive) else "needs_review"
    conn.execute(
        """UPDATE stories SET status=?, sensitive=?, sensitive_reason=?, owner_interest=?, summary_json=?,
           summarized_article_count=?, updated_at=?, approved_by=?, approved_at=? WHERE id=?""",
        (status, int(sensitive), "; ".join(reasons), int(owner), json.dumps(summary, ensure_ascii=False),
         len(articles), now_iso(),
         "auto" if status == "published" else None, now_iso() if status == "published" else None, story_id),
    )
    conn.commit()
    return status


def summarize_pending(conn, client, auto_publish: bool = False) -> dict[int, str]:
    results = {}
    for row in stories_needing_summary(conn):
        try:
            results[row["id"]] = summarize_story(conn, client, row["id"], auto_publish)
        except Exception as exc:
            log.error("story %s failed: %s", row["id"], exc)
            results[row["id"]] = f"error: {exc}"
    return results
