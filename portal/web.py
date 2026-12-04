"""Public website + editor review queue. Server-rendered, no JavaScript needed."""
import hmac
import json
import os
from functools import wraps

from flask import Flask, Response, abort, g, redirect, render_template, request, url_for

from . import db
from .i18n import make_t
from .sources import sources_by_id

DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "docs")
MAX_FIELD = 5000


def create_app(db_path: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    sources = sources_by_id()

    def conn():
        if "conn" not in g:
            g.conn = db.connect(app.config["DB_PATH"])
        return g.conn

    @app.teardown_appcontext
    def close(_exc):
        c = g.pop("conn", None)
        if c is not None:
            c.close()

    @app.context_processor
    def inject():
        lang = request.args.get("lang", "ne")
        if lang not in ("ne", "en"):
            lang = "ne"
        return {"lang": lang, "other": "en" if lang == "ne" else "ne", "t": make_t(lang), "sources": sources}

    def lang() -> str:
        value = request.args.get("lang", "ne")
        return value if value in ("ne", "en") else "ne"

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
            return render_template("submit.html", done=False, error=False)
        f = {k: (request.form.get(k) or "").strip()[:MAX_FIELD] for k in ("name", "contact", "title", "body", "evidence")}
        if not f["title"] or not f["body"]:
            return render_template("submit.html", done=False, error=True, form=f), 400
        conn().execute(
            "INSERT INTO submissions (created_at, name, contact, lang, title, body, evidence) VALUES (?,?,?,?,?,?,?)",
            (db.now_iso(), f["name"], f["contact"], lang(), f["title"], f["body"], f["evidence"]),
        )
        conn().commit()
        return render_template("submit.html", done=True, error=False)

    @app.get("/standards")
    def standards():
        name = "EDITORIAL_CHARTER.ne.md" if lang() == "ne" else "EDITORIAL_CHARTER.md"
        with open(os.path.join(DOCS_DIR, name), encoding="utf-8") as fh:
            text = fh.read()
        return render_template("standards.html", text=text)

    @app.get("/corrections")
    def corrections():
        rows = conn().execute("SELECT * FROM corrections ORDER BY created_at DESC").fetchall()
        return render_template("corrections.html", rows=rows)

    # ---------- editor area ----------
    def require_editor(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            password = os.environ.get("EDITOR_PASSWORD")
            auth = request.authorization
            if not password:
                return Response("Set EDITOR_PASSWORD to enable the editor area.", 503)
            if not auth or not hmac.compare_digest(auth.password or "", password):
                return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="editor"'})
            g.editor = auth.username or "editor"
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
        if action == "publish":
            if not summary.get("headline_ne") or not summary.get("headline_en"):
                return Response("Both headlines are required before publishing.", 400)
            conn().execute(
                "UPDATE stories SET status='published', summary_json=?, approved_by=?, approved_at=?, updated_at=? WHERE id=?",
                (json.dumps(summary, ensure_ascii=False), g.editor, db.now_iso(), db.now_iso(), story_id),
            )
        elif action == "reject":
            conn().execute("UPDATE stories SET status='rejected', updated_at=? WHERE id=?", (db.now_iso(), story_id))
        elif action == "correct":
            text = (request.form.get("correction") or "").strip()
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
