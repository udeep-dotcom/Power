"""Command line.

  python -m portal ingest       # fetch feeds
  python -m portal cluster      # group articles into stories
  python -m portal summarize    # draft summaries with Claude (needs credentials)
  python -m portal run          # ingest + cluster + summarize (put this on a 15-minute schedule)
  python -m portal serve        # run the website on http://127.0.0.1:5000
  python -m portal demo         # load FICTIONAL sample data to preview the site without network or API
"""
import argparse
import logging
import os

from . import db
from .cluster import cluster_new_articles
from .ingest import ingest_all
from .sources import load_sources


def _auto_publish() -> bool:
    return os.environ.get("AUTO_PUBLISH", "false").lower() == "true"


def _summarize(conn):
    import anthropic

    from .summarize import summarize_pending

    return summarize_pending(conn, anthropic.Anthropic(), auto_publish=_auto_publish())


def main() -> None:
    parser = argparse.ArgumentParser(prog="portal")
    parser.add_argument("command", choices=["ingest", "cluster", "summarize", "run", "serve", "demo"])
    parser.add_argument("--only-verified", action="store_true", help="ingest only sources marked verified")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if args.command == "serve":
        from .web import create_app

        create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
        return

    conn = db.connect()
    if args.command == "demo":
        from .demo import load_demo

        print(f"Loaded {load_demo(conn)} fictional demo stories. Run: python -m portal serve")
        return
    if args.command in ("ingest", "run"):
        sources = [s for s in load_sources() if s["verified"] or not args.only_verified]
        print("ingest:", ingest_all(conn, sources))
    if args.command in ("cluster", "run"):
        print("clustered:", cluster_new_articles(conn))
    if args.command in ("summarize", "run"):
        print("summaries:", _summarize(conn))


if __name__ == "__main__":
    main()
