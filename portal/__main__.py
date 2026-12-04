"""Command line.

  python -m portal check-feeds [--save]  # test feeds, find the right URL, optionally save to config
  python -m portal check                 # launch readiness checklist
  python -m portal ingest | cluster | summarize | run
  python -m portal worker                # run the pipeline every 15 minutes + daily backup (production)
  python -m portal serve                 # development web server on http://127.0.0.1:5000
  python -m portal demo                  # load FICTIONAL sample data to preview the site
"""
import argparse
import logging
import os
import sys

from . import db


def main() -> None:
    parser = argparse.ArgumentParser(prog="portal")
    parser.add_argument("command", choices=["ingest", "cluster", "summarize", "run", "serve", "demo",
                                            "worker", "check", "check-feeds"])
    parser.add_argument("--only-verified", action="store_true", help="ingest only sources marked verified")
    parser.add_argument("--save", action="store_true", help="check-feeds: write working URLs to config")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if args.command == "serve":
        from .web import create_app

        create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
        return
    if args.command == "check-feeds":
        from .ops import check_feeds

        report = check_feeds(update_config=args.save)
        for r in report:
            print(f"{'OK  ' if r['ok'] else 'FAIL'} {r['id']:<18} {r['feed'] or '-':<60} {r['note']}")
        print(f"\n{sum(r['ok'] for r in report)}/{len(report)} feeds working." +
              (" Saved to config/sources.json." if args.save else " Run with --save to store them."))
        return
    if args.command == "check":
        from .ops import launch_check

        results = launch_check()
        for ok, msg in results:
            print(f"[{'x' if ok else ' '}] {msg}")
        missing = sum(not ok for ok, _ in results)
        print("\nReady to launch." if not missing else f"\n{missing} item(s) left before launch.")
        sys.exit(1 if missing else 0)
    if args.command == "worker":
        from .ops import worker

        worker(int(os.environ.get("INTERVAL_MINUTES", "15")))
        return

    conn = db.connect()
    if args.command == "demo":
        from .demo import load_demo

        print(f"Loaded {load_demo(conn)} fictional demo stories. Run: python -m portal serve")
        return
    if args.command in ("ingest", "run"):
        from .ingest import ingest_all
        from .sources import load_sources

        sources = [s for s in load_sources() if s["verified"] or not args.only_verified]
        print("ingest:", ingest_all(conn, sources))
    if args.command in ("cluster", "run"):
        from .cluster import cluster_new_articles

        print("clustered:", cluster_new_articles(conn))
    if args.command in ("summarize", "run"):
        import anthropic

        from .summarize import summarize_pending

        auto = os.environ.get("AUTO_PUBLISH", "false").lower() == "true"
        print("summaries:", summarize_pending(conn, anthropic.Anthropic(), auto_publish=auto))


if __name__ == "__main__":
    main()
