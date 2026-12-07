"""Check the public Pages deployment independently of the refresh job."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen


def check(manifest, now):
    updated = datetime.fromisoformat(manifest["generated_at"])
    if not timedelta(0) <= now - updated <= timedelta(days=9):
        raise ValueError(f"Published mirror is outside its nine-day freshness window: {updated}")
    if not any(row["status"] == "ok" for row in manifest["results"]):
        raise ValueError("Published manifest has no successful refreshes")
    stale = [row["url"] for row in manifest["results"] if row["status"] == "stale"]
    if stale:
        print("::warning::Retained copies in published mirror: " + ", ".join(stale))


if __name__ == "__main__":
    base = json.loads(Path("config.json").read_text())["site_base_url"].rstrip("/")
    with urlopen(base + "/_status/manifest.json", timeout=30) as response:
        check(json.load(response), datetime.now(timezone.utc))
