"""Group articles about the same event into stories.

Uses character 3-gram cosine similarity on headline + excerpt. Character n-grams
work on Devanagari without a Nepali tokenizer. Clustering is per language in v1;
Nepali<->English matching is a v2 item (see docs/PRODUCT_SPEC.md 5.2).
"""
import math
import re
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone

from .db import now_iso

DEFAULT_THRESHOLD = 0.30
WINDOW_HOURS = 48
NGRAM = 3


def normalize(text: str) -> str:
    # Remove punctuation/symbols by Unicode category. Do NOT use regex \w here:
    # it does not match Devanagari vowel signs (matras) and would break Nepali words.
    kept = "".join(" " if unicodedata.category(ch)[0] in "PS" else ch for ch in text.lower())
    return " " + re.sub(r"\s+", " ", kept).strip() + " "


def ngrams(text: str, n: int = NGRAM) -> Counter:
    text = normalize(text)
    return Counter(text[i:i + n] for i in range(len(text) - n + 1))


def cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b[k] for k, v in a.items() if k in b)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())))


def article_vector(row) -> Counter:
    # Headline counted twice: it is the strongest signal of what the event is.
    return ngrams(f"{row['title']} {row['title']} {row['excerpt']}")


def cluster_new_articles(conn, threshold: float = DEFAULT_THRESHOLD) -> int:
    """Assign every unclustered article from the recent window to a story. Returns count assigned."""
    since = (datetime.now(timezone.utc) - timedelta(hours=WINDOW_HOURS)).isoformat()
    recent = conn.execute(
        "SELECT * FROM articles WHERE published_at >= ? ORDER BY published_at", (since,)
    ).fetchall()

    # Story "centroid" = summed n-gram counts of its member articles.
    centroids: dict[int, Counter] = {}
    story_lang: dict[int, str] = {}
    for row in recent:
        if row["story_id"] is not None:
            centroids.setdefault(row["story_id"], Counter()).update(article_vector(row))
            story_lang[row["story_id"]] = row["lang"]

    assigned = 0
    for row in recent:
        if row["story_id"] is not None:
            continue
        vec = article_vector(row)
        best_id, best_score = None, 0.0
        for sid, centroid in centroids.items():
            if story_lang[sid] != row["lang"]:
                continue
            score = cosine(vec, centroid)
            if score > best_score:
                best_id, best_score = sid, score
        if best_id is None or best_score < threshold:
            ts = now_iso()
            best_id = conn.execute(
                "INSERT INTO stories (lang, created_at, updated_at) VALUES (?, ?, ?)", (row["lang"], ts, ts)
            ).lastrowid
            centroids[best_id] = Counter()
            story_lang[best_id] = row["lang"]
        conn.execute("UPDATE articles SET story_id = ? WHERE id = ?", (best_id, row["id"]))
        conn.execute("UPDATE stories SET updated_at = ? WHERE id = ?", (now_iso(), best_id))
        centroids[best_id].update(vec)
        assigned += 1
    conn.commit()
    return assigned
