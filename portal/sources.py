import json
import os

CONFIG_DIR = os.path.join(os.path.dirname(__file__), "..", "config")


def _load(name: str) -> dict:
    with open(os.path.join(CONFIG_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def load_sources() -> list[dict]:
    return _load("sources.json")["sources"]


def sources_by_id() -> dict[str, dict]:
    return {s["id"]: s for s in load_sources()}


def load_keywords() -> dict[str, list[str]]:
    data = _load("sensitive_keywords.json")
    return {"sensitive": data["sensitive"], "owner_interest": data["owner_interest"]}


def load_site() -> dict:
    site = _load("site.json")
    site["base_url"] = os.environ.get("PORTAL_BASE_URL", site["base_url"]).rstrip("/")
    return site
