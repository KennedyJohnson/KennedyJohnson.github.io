"""Fetch total Cloudflare Web Analytics page views for Gopher X Metro -> docs/data/analytics.json."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone

ACCOUNT = "5e857fec77c88383bf9b2efc4b9d576d"
SITE_TAG = "07cf1456d56a4e649da9b27bb8574631"
OUT = "docs/data/analytics.json"
# Cloudflare Web Analytics was added to the portfolio (Sep 30) and Gopher X Metro (Oct 2), 2026.
SINCE = datetime(2026, 9, 30, tzinfo=timezone.utc)
CHUNK = timedelta(days=90)  # GraphQL caps one query at 93 days.

QUERY = """
query($acct: String!, $tag: String!, $start: Time!, $end: Time!) {
  viewer { accounts(filter: {accountTag: $acct}) {
    rumPageloadEventsAdaptiveGroups(limit: 1,
      filter: {siteTag: $tag, datetime_geq: $start, datetime_lt: $end, bot: 0}) {
      count
    }
  } }
}"""

def page_views(start, end):
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/graphql",
        data=json.dumps({"query": QUERY, "variables": {
            "acct": ACCOUNT, "tag": SITE_TAG,
            "start": start.isoformat().replace("+00:00", "Z"),
            "end": end.isoformat().replace("+00:00", "Z")}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['CF_API_TOKEN']}",
                 "Content-Type": "application/json"})
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        raise SystemExit(f"Cloudflare API error: {body['errors']}")
    groups = body["data"]["viewer"]["accounts"][0]["rumPageloadEventsAdaptiveGroups"]
    return groups[0]["count"] if groups else 0

now = datetime.now(timezone.utc).replace(microsecond=0)
views = 0
start = SINCE
while start < now:
    stop = min(start + CHUNK, now)
    views += page_views(start, stop)
    start = stop

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump({"page_views": views,
               "since": SINCE.date().isoformat(), "updated": now.date().isoformat()}, f, indent=2)
    f.write("\n")
print(f"{views} page views since {SINCE.date()}")
