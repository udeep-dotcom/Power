# Neutral Nepali news portal (working name: [PORTAL NAME])

A bilingual (नेपाली / English) news portal that shows **how every outlet covered the same event**, with a neutral, source-attributed summary, clickbait-vs-plain headline comparison, a reader issue-submission form, and a public corrections log.

## Documents
- `docs/EDITORIAL_CHARTER.md` / `docs/EDITORIAL_CHARTER.ne.md` — public editorial charter (fill in the `[ ]` placeholders; have a Nepali editor review the Nepali text).
- `docs/PRODUCT_SPEC.md` — what v1 does, why, and what is deferred.

## Quick start
```bash
pip install -r requirements.txt
python -m pytest                 # run tests (no network or API needed)

python -m portal demo            # load FICTIONAL demo data
EDITORS=editor:change-me python -m portal serve   # http://127.0.0.1:5000 ; editor area at /admin
```

## Going live
See **[DEPLOY.md](DEPLOY.md)**: domain, server, one-command start with automatic HTTPS (`docker compose up -d --build`).

Useful commands:
- `python -m portal check-feeds --save`: test feeds, discover the right URLs, save them
- `python -m portal check`: launch readiness checklist
- `python -m portal worker`: pipeline every 15 minutes + daily backup

Every story goes to the editor queue (`/admin`) before publication. `AUTO_PUBLISH=true` lets non-sensitive stories publish automatically; stories that are sensitive or touch the owners' business interests (`config/sensitive_keywords.json`) **always** need an editor.

## Pipeline
`ingest` (RSS only; headline, link, ≤300-char excerpt; honours robots.txt) → `cluster` (character n-gram similarity, per language) → `summarize` (Claude, strict JSON schema, guardrails enforced in code) → editor review → website.

## Security and privacy
- Editor area: named editor logins, CSRF protection, slowed-down password guessing.
- Submission form: spam trap + 5 per hour limit. **IP addresses are never stored** (only a keyed hash, used for the rate limit) to protect people who report issues.
- Security headers, HTTPS with HSTS (via Caddy), runs as a non-root user.

## Known limits of v1
- Nepali and English articles about the same event are not yet grouped together.
- Clustering threshold (0.30) needs tuning on a week of real data.
- Single-outlet stories are not summarized: there is nothing to compare.
