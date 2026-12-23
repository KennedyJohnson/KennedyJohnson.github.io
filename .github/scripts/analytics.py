"""Fetch total Cloudflare Web Analytics page views and visits for Gopher X Metro -> docs/data/analytics.json."""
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
      sum { visits }
    }
  } }
}"""

def totals(start, end):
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
    g = groups[0] if groups else {"count": 0, "sum": {"visits": 0}}
    return g["count"], g["sum"]["visits"]

now = datetime.now(timezone.utc).replace(microsecond=0)
views = visits = 0
start = SINCE
while start < now:
    stop = min(start + CHUNK, now)
    v, s = totals(start, stop)
    views += v
    visits += s
    start = stop

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump({"page_views": views, "visits": visits,
               "since": SINCE.date().isoformat(), "updated": now.date().isoformat()}, f, indent=2)
    f.write("\n")
print(f"{views} page views, {visits} visits since {SINCE.date()}")
