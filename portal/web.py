"""Public website + editor review queue. Server-rendered, no JavaScript needed."""
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timedelta, timezone
from functools import wraps

import markdown as md
from flask import Flask, Response, abort, g, redirect, render_template, request, url_for
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

from . import db
from .i18n import make_t
from .sources import load_site, sources_by_id

DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "docs")
MAX_FIELD = 5000
SUBMISSIONS_PER_HOUR = 5
NEPAL_TZ = timezone(timedelta(hours=5, minutes=45))  # Nepal has no daylight saving

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                               "form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


def load_editors() -> dict[str, str]:
    """EDITORS="ram:password1,sita:password2". EDITOR_PASSWORD alone gives a single user 'editor'."""
    editors = {}
    for pair in filter(None, (p.strip() for p in os.environ.get("EDITORS", "").split(","))):
        name, _, password = pair.partition(":")
        if name and password:
            editors[name.strip()] = password
    if not editors and os.environ.get("EDITOR_PASSWORD"):
        editors["editor"] = os.environ["EDITOR_PASSWORD"]
    return editors


def create_app(db_path: str | None = None) -> Flask:
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.config.update(
        DB_PATH=db_path,
        MAX_CONTENT_LENGTH=64 * 1024,
        SECRET_KEY=os.environ.get("SECRET_KEY") or os.urandom(32),
    )
    sources = sources_by_id()
    site = load_site()

    def conn():
        if "conn" not in g:
            g.conn = db.connect(app.config["DB_PATH"])
        return g.conn

    @app.teardown_appcontext
    def close(_exc):
        c = g.pop("conn", None)
        if c is not None:
            c.close()

    def lang() -> str:
        value = request.args.get("lang", "ne")
        return value if value in ("ne", "en") else "ne"

    def sign(value: str) -> str:
        return hmac.new(app.config["SECRET_KEY"] if isinstance(app.config["SECRET_KEY"], bytes)
                        else app.config["SECRET_KEY"].encode(), value.encode(), hashlib.sha256).hexdigest()

    @app.context_processor
    def inject():
        current = lang()
        return {
            "lang": current, "other": "en" if current == "ne" else "ne", "t": make_t(current),
            "sources": sources, "site": site, "site_name": site[f"name_{current}"],
            "site_description": site[f"description_{current}"],
            "csrf": sign("csrf:" + g.editor) if "editor" in g else "",
        }

    @app.template_filter("npt")
    def nepal_time(iso: str | None) -> str:
        if not iso:
            return ""
        try:
            return datetime.fromisoformat(iso).astimezone(NEPAL_TZ).strftime("%Y-%m-%d %H:%M NPT")
        except ValueError:
            return iso

    @app.after_request
    def headers(resp):
        for key, value in SECURITY_HEADERS.items():
            resp.headers.setdefault(key, value)
        if request.path.startswith("/admin"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("404.html"), 404

    def load_story(row) -> dict:
        articles = conn().execute(
            "SELECT * FROM articles WHERE story_id = ? ORDER BY published_at", (row["id"],)
        ).fetchall()
        summary = db.story_summary(row) or {}
        ratings = {r["article_id"]: r for r in summary.get("headline_ratings", [])}
        worst = max(ratings.values(), key=lambda r: r["score"], default=None)
        worst_article = next((a for a in articles if worst and a["id"] == worst["article_id"]), None)
        return {
            "row": row,
            "summary": summary,
            "articles": articles,
            "ratings": ratings,
            "outlets": sorted({a["source_id"] for a in articles}),
            "clickbait": (worst_article, worst) if worst and worst["score"] >= 2 else None,
        }

    # ---------- public pages ----------
    @app.get("/")
    def home():
        rows = conn().execute(
            "SELECT * FROM stories WHERE status = 'published' ORDER BY updated_at DESC LIMIT 50"
        ).fetchall()
        stories = [load_story(r) for r in rows]
        stories.sort(key=lambda s: len(s["outlets"]), reverse=True)
        return render_template("index.html", stories=stories)

    @app.get("/story/<int:story_id>")
    def story(story_id: int):
        row = conn().execute("SELECT * FROM stories WHERE id = ? AND status = 'published'", (story_id,)).fetchone()
        if row is None:
            abort(404)
        corrections = conn().execute(
            "SELECT * FROM corrections WHERE story_id = ? ORDER BY created_at", (story_id,)
        ).fetchall()
        return render_template("story.html", s=load_story(row), corrections=corrections)

    @app.route("/submit", methods=["GET", "POST"])
    def submit():
        if request.method == "GET":
            return render_template("submit.html", done=False, error=None)
        if request.form.get("website"):  # honeypot: invisible to people, filled in by spam bots
            return render_template("submit.html", done=True, error=None)
        f = {k: (request.form.get(k) or "").strip()[:MAX_FIELD] for k in ("name", "contact", "title", "body", "evidence")}
        if not f["title"] or not f["body"]:
            return render_template("submit.html", done=False, error="required", form=f), 400
        # Store only a keyed hash of the IP, never the IP itself: sources must be protected.
        ip_hash = sign("ip:" + (request.remote_addr or ""))
        since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        recent = conn().execute(
            "SELECT COUNT(*) FROM submissions WHERE ip_hash = ? AND created_at >= ?", (ip_hash, since)
        ).fetchone()[0]
        if recent >= SUBMISSIONS_PER_HOUR:
            return render_template("submit.html", done=False, error="rate", form=f), 429
        conn().execute(
            "INSERT INTO submissions (created_at, name, contact, lang, title, body, evidence, ip_hash)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (db.now_iso(), f["name"], f["contact"], lang(), f["title"], f["body"], f["evidence"], ip_hash),
        )
        conn().commit()
        return render_template("submit.html", done=True, error=None)

    @app.get("/standards")
    def standards():
        name = "EDITORIAL_CHARTER.ne.md" if lang() == "ne" else "EDITORIAL_CHARTER.md"
        with open(os.path.join(DOCS_DIR, name), encoding="utf-8") as fh:
            html = md.markdown(fh.read())  # our own trusted file, not user input
        return render_template("standards.html", html=Markup(html))

    @app.get("/sources")
    def sources_page():
        return render_template("sources.html", source_list=list(sources.values()))

    @app.get("/corrections")
    def corrections():
        rows = conn().execute("SELECT * FROM corrections ORDER BY created_at DESC").fetchall()
        return render_template("corrections.html", rows=rows)

    @app.get("/healthz")
    def healthz():
        conn().execute("SELECT 1").fetchone()
        return {"status": "ok"}

    @app.get("/robots.txt")
    def robots():
        body = f"User-agent: *\nDisallow: /admin\nSitemap: {site['base_url']}/sitemap.xml\n"
        return Response(body, mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        rows = conn().execute(
            "SELECT id, updated_at FROM stories WHERE status='published' ORDER BY updated_at DESC LIMIT 1000"
        ).fetchall()
        base = site["base_url"]
        urls = [f"<url><loc>{base}{p}</loc></url>" for p in ("/", "/standards", "/sources", "/corrections")]
        urls += [f"<url><loc>{base}/story/{r['id']}</loc><lastmod>{r['updated_at'][:10]}</lastmod></url>" for r in rows]
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' \
              + "".join(urls) + "</urlset>"
        return Response(xml, mimetype="application/xml")

    # ---------- editor area ----------
    def require_editor(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            editors = load_editors()
            if not editors:
                return Response("Set EDITORS (or EDITOR_PASSWORD) to enable the editor area.", 503)
            auth = request.authorization
            expected = editors.get(auth.username) if auth and auth.username else None
            if expected is None or not hmac.compare_digest((auth.password or "").encode(), expected.encode()):
                time.sleep(0.5)  # slow down password guessing
                return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="editor"'})
            g.editor = auth.username
            # Browsers resend Basic auth automatically, so every POST must carry our token (CSRF protection).
            if request.method == "POST" and not hmac.compare_digest(
                request.form.get("csrf", ""), sign("csrf:" + g.editor)
            ):
                abort(403)
            return view(*args, **kwargs)
        return wrapped

    @app.get("/admin")
    @require_editor
    def admin():
        queue = conn().execute(
            "SELECT * FROM stories WHERE status = 'needs_review' ORDER BY sensitive DESC, updated_at DESC"
        ).fetchall()
        subs = conn().execute("SELECT * FROM submissions WHERE status = 'new' ORDER BY created_at DESC").fetchall()
        published = conn().execute(
            "SELECT * FROM stories WHERE status = 'published' ORDER BY updated_at DESC LIMIT 30"
        ).fetchall()
        return render_template(
            "admin.html", queue=[load_story(r) for r in queue], subs=subs, published=[load_story(r) for r in published]
        )

    @app.post("/admin/story/<int:story_id>")
    @require_editor
    def admin_story(story_id: int):
        row = conn().execute("SELECT * FROM stories WHERE id = ?", (story_id,)).fetchone()
        if row is None:
            abort(404)
        action = request.form.get("action")
        summary = db.story_summary(row) or {}
        for key in ("headline_ne", "headline_en"):
            if request.form.get(key):
                summary[key] = request.form[key].strip()
        # Editor edits to summary points. An emptied point (both languages blank) is removed.
        if action == "publish" and summary.get("bullets"):
            edited = []
            for i, bullet in enumerate(summary["bullets"]):
                ne = request.form.get(f"bullet_{i}_ne")
                en = request.form.get(f"bullet_{i}_en")
                if ne is None and en is None:
                    edited.append(bullet)
                    continue
                ne, en = (ne or "").strip()[:MAX_FIELD], (en or "").strip()[:MAX_FIELD]
                if ne or en:
                    edited.append({**bullet, "text_ne": ne, "text_en": en})
            summary["bullets"] = edited
        if action == "publish":
            if not summary.get("headline_ne") or not summary.get("headline_en") or not summary.get("bullets"):
                return Response("Both headlines and a summary are required before publishing.", 400)
            conn().execute(
                "UPDATE stories SET status='published', summary_json=?, approved_by=?, approved_at=?, updated_at=? WHERE id=?",
                (json.dumps(summary, ensure_ascii=False), g.editor, db.now_iso(), db.now_iso(), story_id),
            )
        elif action == "reject":
            conn().execute("UPDATE stories SET status='rejected', updated_at=? WHERE id=?", (db.now_iso(), story_id))
        elif action == "unpublish":
            conn().execute("UPDATE stories SET status='needs_review', updated_at=? WHERE id=?", (db.now_iso(), story_id))
        elif action == "correct":
            text = (request.form.get("correction") or "").strip()[:MAX_FIELD]
            if text:
                conn().execute(
                    "INSERT INTO corrections (story_id, created_at, text) VALUES (?,?,?)", (story_id, db.now_iso(), text)
                )
        else:
            abort(400)
        conn().commit()
        return redirect(url_for("admin"))

    @app.post("/admin/submission/<int:sub_id>")
    @require_editor
    def admin_submission(sub_id: int):
        status = request.form.get("status")
        if status not in ("investigating", "dismissed"):
            abort(400)
        conn().execute("UPDATE submissions SET status=? WHERE id=?", (status, sub_id))
        conn().commit()
        return redirect(url_for("admin"))

    return app

