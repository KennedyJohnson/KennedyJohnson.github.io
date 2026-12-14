"""Weekly check that every live project is up and its data is fresh. Exits 1 with a report if not."""
import json
import ssl
import sys
import urllib.request
from datetime import datetime, timezone

import certifi

# Use certifi's CA list: on Windows the stdlib default also trusts the OS root store, which Python reads without honoring its blocklist.
TLS = ssl.create_default_context(cafile=certifi.where())

GH = "https://kennedyjohnson.github.io"
# (name, url that must load, freshness json url or None, json key holding a date, max age in days)
CHECKS = [
    ("Portfolio", f"{GH}/", None, None, None),
    ("Living Quality Map", "https://twin-cities-living-quality-map.ken-j.workers.dev/",
     "https://twin-cities-living-quality-map.ken-j.workers.dev/data/last_updated.json", "updated", 45),
    ("Property Assessment", f"{GH}/twin-cities-property-assessment/",
     f"{GH}/twin-cities-property-assessment/data/summary.json", "built", 60),
    ("Flight Delays", f"{GH}/will-my-flight-be-delayed/",
     f"{GH}/will-my-flight-be-delayed/data/metrics.json", "schedule_through", 150),
    ("Movie Recommender", f"{GH}/movie-tv-recommender/",
     f"{GH}/movie-tv-recommender/data/last_updated.json", "updated", 45),
    ("Gopher X Metro", "https://gopher-x-metro.github.io/",
     "https://gopher-x-metro.github.io/data/last_updated.json", "updated", 14),
    ("Metro Transit Delays", f"{GH}/metro-transit-delays/",
     f"{GH}/metro-transit-delays/data/meta.json", "updated", 3),
    ("Creekside", f"{GH}/creekside/", None, None, None),
    ("Rubik's Cube Solver", f"{GH}/rubiks-cube-solver/", None, None, None),
    ("Social Media Data Story", f"{GH}/social-media-analysis/", None, None, None),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "portfolio-health-check"})
    with urllib.request.urlopen(req, timeout=60, context=TLS) as r:
        return r.read()


def check_repo_descriptions():
    """Every public repo on the profile needs a description."""
    url = "https://api.github.com/users/KennedyJohnson/repos?per_page=100&type=owner"
    req = urllib.request.Request(url, headers={
        "User-Agent": "portfolio-health-check", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=60, context=TLS) as r:
            repos = json.load(r)
    except Exception as e:
        return [f"**GitHub repo descriptions**: couldn't list repos ({e})"]
    missing = [r["name"] for r in repos if not (r.get("description") or "").strip()]
    if not missing:
        print("ok   GitHub repo descriptions")
        return []
    return [f"**GitHub repo descriptions**: missing on {', '.join(f'`{n}`' for n in missing)}."]


problems = []
for name, page, fresh_url, key, max_days in CHECKS:
    try:
        get(page)
    except Exception as e:
        problems.append(f"**{name}** is down: {page} ({e})")
        continue
    if not fresh_url:
        print(f"ok   {name}")
        continue
    try:
        when = datetime.fromisoformat(json.loads(get(fresh_url))[key].replace("Z", "+00:00"))
        when = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - when).days
    except Exception as e:
        problems.append(f"**{name}**: couldn't read freshness from {fresh_url} ({e})")
        continue
    status = "ok" if age <= max_days else "STALE"
    print(f"{status:<5}{name}: data {age} days old (limit {max_days})")
    if age > max_days:
        problems.append(f"**{name}** data is {age} days old (limit {max_days}). Check its refresh workflow.")

problems += check_repo_descriptions()

if problems:
    with open("health_report.md", "w") as f:
        f.write("\n".join(f"- {p}" for p in problems) + "\n")
    print("\n".join(problems))
    sys.exit(1)
