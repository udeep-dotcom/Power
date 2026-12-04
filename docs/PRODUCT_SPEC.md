# Product Specification — First Version (v1)

**Status:** Draft 0.1
**Languages:** Nepali and English, both first-class.

## 1. What v1 must prove

One question: **will readers come back daily to a site that shows how every outlet covered the same event, with a neutral summary?**
Everything not needed to answer that is deferred.

## 2. Core features (v1)

| # | Feature | What the reader sees |
|---|---------|----------------------|
| F1 | **Story clusters** | One card per event, not one per article. |
| F2 | **Side-by-side coverage** | For each event: every outlet's original headline, with a link to the original article. |
| F3 | **Neutral headline + summary** | A plain headline and 3–5 bullet summary, in Nepali and English, each bullet attributed to its source outlets. |
| F4 | **Clickbait vs. plain headline** | Original headlines rated for sensationalism; the worst shown beside a plain rewrite. |
| F5 | **Fact vs. claim labels** | Each bullet marked "Established" or "Claim — according to X". |
| F6 | **Issue submission form** | Anyone can submit an ignored issue with evidence. Goes to the editor's queue, never auto-published. |
| F7 | **Standards, ownership & corrections pages** | Charter, ownership disclosure, corrections log. |
| F8 | **Editor review queue** | Editor approves/rejects/edits every machine draft before it is public (v1 default). |

**Deferred to v2+:** promise tracker, regulation/policy tracker, RTI document library, English diaspora email digest, user accounts, comments, mobile app.

## 3. Legal & ethical boundaries (built into the code)

- **Collect only via RSS/feeds**, honour `robots.txt`, identify the crawler honestly, poll no more than every 15 minutes per outlet.
- **Store only headline, link, publication time and a short excerpt (≤ 300 characters).** Never store or republish full article text.
- Every story page links to all original articles. Our text is our own summary, not a copy.
- Machine summaries are **restatements of what sources reported**. The model is instructed not to add facts, and the prompt gives it only the headlines and excerpts.

## 4. Sources (initial list — verify feed URLs before launch)

Aim for **range of political leaning**, not just size. Initial candidates (feed URLs in `config/sources.json`, all marked unverified):

- Nepali: Onlinekhabar, Setopati, Ratopati, Ukaalo, Nagarik, Kantipur
- English: The Kathmandu Post, Onlinekhabar English, My Republica, The Rising Nepal (state-owned — include it; state framing is itself useful to compare)

The editor should document each outlet's known ownership/leaning on a public "About our sources" page. Do not add or drop outlets to tilt the picture.

## 5. System design

```
  feeds ──► ingest ──► articles (SQLite)
                          │
                          ▼
                       cluster ──► stories (draft)
                          │
                          ▼
                     summarize (Claude) ──► neutral headline, bullets, flags
                          │
                          ▼
                   review queue (editor) ──► published ──► website (NE / EN)
```

### 5.1 Ingest (`portal/ingest.py`)
- For each source: check `robots.txt`, fetch feed, parse with `feedparser`.
- Strip HTML from excerpts, truncate to 300 chars, de-duplicate by URL.

### 5.2 Clustering (`portal/cluster.py`)
- Articles from the last 48 hours are compared using **character 3-gram similarity** of headline + excerpt. Character n-grams work for Devanagari without a Nepali tokenizer.
- An article joins the most similar open story if similarity ≥ threshold (default 0.30, tune on real data); otherwise it starts a new story.
- **Known limitation:** Nepali and English articles about the same event won't cluster together in v1. **v2 fix:** use a multilingual embedding model, or ask Claude to match English and Nepali clusters.

### 5.3 Summary (`portal/summarize.py`)
- Runs only on stories with ≥ 2 outlets (a single-outlet story has nothing to compare).
- Uses Claude with a strict JSON schema. Output: neutral headline (NE + EN), 3–5 bullets (NE + EN) each with `type: established|claim` and `sources: [outlet ids]`, per-headline sensationalism score 0–3 with a reason, `disagreements` between outlets, and `sensitive: bool` with reason.
- **Guardrails:** model sees only our stored headlines/excerpts; prompt forbids outside facts and loaded adjectives; any bullet citing an outlet not in the cluster is dropped in code.

### 5.4 Review (`/admin`)
- v1 default: **every** story needs editor approval (`AUTO_PUBLISH=false`).
- Later, non-sensitive stories may auto-publish; sensitive ones (keyword list + model flag + owner-interest keywords such as mining) always need approval.
- Editor can edit the headline/summary before publishing. Each published story records who approved it.

### 5.5 Website (`portal/web.py`)
- Flask + Jinja templates, server-rendered, works on slow mobile connections, no JavaScript required.
- Routes: `/` home, `/story/<id>`, `/submit`, `/standards`, `/corrections`, `/admin`. Language via `?lang=ne|en` (default Nepali).

## 6. Data model (SQLite for v1; Postgres when traffic justifies it)

- `articles(id, source_id, lang, url UNIQUE, title, excerpt, published_at, fetched_at, story_id)`
- `stories(id, created_at, updated_at, status[draft|summarized|needs_review|published|rejected], sensitive, sensitive_reason, summary_json, approved_by, approved_at)`
- `submissions(id, created_at, name, contact, lang, title, body, evidence, status)`
- `corrections(id, story_id, created_at, text)`

## 7. Running costs (rough)

- Server: a small VPS is enough for v1.
- Claude API: roughly a few dollars a day at ~100 summarized stories/day (short inputs). Measure in the first week.
- The biggest real cost is **the editor's time**. Budget for one part-time editor from day one.

## 8. Success metrics (first 90 days)

- Returning readers per week (the key number).
- Share of stories with ≥ 3 outlets (shows clustering is working).
- Editor time per story (target: < 3 minutes).
- Corrections per 100 stories (should be low but **not zero** — zero usually means mistakes aren't being caught).
- Number of credible reader submissions.

## 9. Open decisions (owner + editor)

1. Portal name and domain.
2. Final outlet list and the public "About our sources" page.
3. Editor hire and Advisory Panel members.
4. Hosting provider and backup plan.
5. When (if ever) to allow auto-publish for non-sensitive stories.
