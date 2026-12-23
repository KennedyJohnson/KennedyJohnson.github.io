#!/usr/bin/env python3
"""Check the portfolio's links, and that its project cards match the profile README.

Parses docs/index.html (plus styles.css) for every href, src, srcset and CSS
url(), then:

  1. local assets exist (cache-buster query strings ignored);
  2. every external link answers (HEAD, falling back to GET);
  3. every project link on the portfolio appears in the profile README and
     every project link in the profile README appears on the portfolio;
  4. every project card title link appears in resume/Kennedy_Johnson_Resume.tex
     and every project link in the resume appears on the portfolio.

Stdlib only, no build step. Run it from anywhere:

    python3 scripts/check_sync.py
    python3 scripts/check_sync.py --offline                  # local assets, profile and resume only
    python3 scripts/check_sync.py --profile ../KennedyJohnson/README.md

Exit status is 0 when everything passes, 1 when a link is broken or a project
list disagrees. Hosts known to block bots are reported as warnings.
"""
import argparse
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
INDEX = DOCS / "index.html"
STYLES = DOCS / "styles.css"
RESUME_TEX = ROOT / "resume" / "Kennedy_Johnson_Resume.tex"
DEFAULT_PROFILE = Path.home() / "Documents" / "Github" / "KennedyJohnson" / "README.md"
REPORT = ROOT / "sync_report.md"

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")
TIMEOUT = 20
WORKERS = 12

# Sections of index.html that hold project cards and the source-code list.
PROJECT_SECTIONS = {"projects", "games", "source"}

# Sites that answer bots with 403/429 even when they work in a browser.
# Their links are checked for shape only, and reported as warnings.
BOT_BLOCKED = {
    "linkedin.com", "www.linkedin.com",
    "x.com", "www.x.com", "twitter.com", "www.twitter.com",
    "reddit.com", "www.reddit.com",
    "zillow.com", "www.zillow.com",
    "tmdb.org", "www.themoviedb.org", "api.themoviedb.org",
    "transtats.bts.gov",
    "static.cloudflareinsights.com",
    "www.cdc.gov", "cdc.gov", "www.fema.gov", "fema.gov",
}

# Portfolio navigation and non-project artifacts that the profile need not repeat.
IGNORED_PROJECT_LINKS = {
    "github.com/kennedyjohnson",          # the profile itself
    "kennedyjohnson.github.io",           # the portfolio itself
}
IGNORED_SUFFIXES = (".pdf",)              # capstone slides, résumé

PROJECT_HOSTS = {"github.com", "kennedyjohnson.github.io", "gopher-x-metro.github.io"}


class Links(HTMLParser):
    """Collect URLs from href/src/srcset/poster attributes and inline CSS."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []            # (url, section id or None)
        self.sections = []
        self._in_style = False
        self._style_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and attrs.get("id"):
            self.sections.append(attrs["id"])
        section = self.sections[-1] if self.sections else None
        for name in ("href", "src", "poster"):
            if attrs.get(name):
                self.urls.append((attrs[name].strip(), section))
        if attrs.get("srcset"):
            for candidate in attrs["srcset"].split(","):
                url = candidate.strip().split()[0] if candidate.strip() else ""
                if url:
                    self.urls.append((url, section))
        if attrs.get("style"):
            self.urls.extend((u, section) for u in css_urls(attrs["style"]))
        if tag == "style":
            self._in_style = True
            self._style_text = []

    def handle_endtag(self, tag):
        if tag == "section" and self.sections:
            self.sections.pop()
        if tag == "style" and self._in_style:
            self._in_style = False
            section = self.sections[-1] if self.sections else None
            self.urls.extend((u, section) for u in css_urls("".join(self._style_text)))

    def handle_data(self, data):
        if self._in_style:
            self._style_text.append(data)


class CardLinks(HTMLParser):
    """Live-site or repo URL of each project card title (h3/h4 a.title-link)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "title-link" in (attrs.get("class") or "").split() and attrs.get("href"):
            self.urls.append(attrs["href"].strip())


def css_urls(text):
    """url(...) targets from a stylesheet or style attribute."""
    return [m.strip("'\" ") for m in re.findall(r"url\(\s*(['\"]?[^)'\"]+)", text)]


def is_external(url):
    return url.startswith(("http://", "https://", "//"))


def local_path(url):
    """File that a relative URL points at, ignoring ?v=N and #fragment."""
    path = unquote(urlsplit(url).path)
    path = path.lstrip("/")
    return DOCS / path


def status(url):
    """HTTP status for a URL, with HEAD then GET. Returns (code, error)."""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, headers={"User-Agent": UA}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT,
                                        context=ssl.create_default_context()) as r:
                return r.status, None
        except urllib.error.HTTPError as e:
            code = e.code
            if method == "HEAD" and code in (403, 405, 429, 501):
                continue  # some servers only answer GET
            if method == "GET" and code in (429, 503):
                continue  # one retry
            return code, None
        except (urllib.error.URLError, socket.timeout, ssl.SSLError, ConnectionError) as e:
            return None, str(getattr(e, "reason", e))
    return None, "no answer"


def sinkholed(host):
    """True when local DNS answers 0.0.0.0/:: (a Pi-hole-style blocklist)."""
    try:
        addrs = {info[4][0] for info in socket.getaddrinfo(host, 443)}
    except socket.gaierror:
        return False
    return bool(addrs) and addrs <= {"0.0.0.0", "::"}


def project_key(url):
    """Normalised identity for a project link (trailing slash and -- for GitHub -- case)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = unquote(parts.path).rstrip("/")
    if host == "github.com":
        path = path.lower()
    return host + path


def project_links(urls):
    """Only live-site and repo links: GitHub repos, GitHub Pages project sites."""
    found = {}
    for url, _ in urls:
        if not is_external(url):
            continue
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        if not (host in PROJECT_HOSTS or host.endswith(".workers.dev")):
            continue
        key = project_key(url)
        if key in IGNORED_PROJECT_LINKS or key.lower().endswith(IGNORED_SUFFIXES):
            continue
        found[key] = url
    return found


def markdown_links(text):
    return [(m, u) for m, u in re.findall(r"\[([^\]]+)\]\(([^)\s]+)\)", text)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", type=Path, default=Path(
        os.environ.get("PROFILE_README", DEFAULT_PROFILE)),
        help="path to KennedyJohnson/README.md")
    ap.add_argument("--offline", action="store_true",
                    help="skip external requests (local assets and profile sync still run)")
    args = ap.parse_args()

    problems, warnings = [], []

    # 1. Collect.
    parser = Links()
    parser.feed(INDEX.read_text())
    urls = parser.urls
    urls += [(u, None) for u in css_urls(STYLES.read_text()) if not is_external(u)]
    portfolio_projects = project_links(
        [(u, s) for u, s in urls if s is None or s in PROJECT_SECTIONS])

    # 2. Local assets.
    local = sorted({u for u, _ in urls if not is_external(u) and not u.startswith(("#", "mailto:", "data:", "javascript:"))})
    missing = [u for u in local if not local_path(u).exists()]
    for u in missing:
        problems.append(f"missing local asset: {u} (looked for {local_path(u).relative_to(ROOT)})")
    print(f"local assets:     {len(local)} checked, {len(missing)} missing")

    # 3. External links.
    external = sorted({u if not u.startswith("//") else "https:" + u for u, _ in urls if is_external(u)})
    dead, blocked, offline_hits = [], [], 0
    if args.offline:
        print(f"external links:   {len(external)} skipped (--offline)")
    else:
        with ThreadPoolExecutor(WORKERS) as pool:
            results = list(pool.map(status, external))
        for url, (code, error) in zip(external, results):
            host = (urlsplit(url).hostname or "").lower()
            if (code and code < 400) or code in (401,):  # 401 means reachable, gated
                continue
            bot_blocked = host in BOT_BLOCKED or host.removeprefix("www.") in BOT_BLOCKED
            if bot_blocked:
                blocked.append(url)
            elif code is None and sinkholed(host):
                warnings.append(f"blocked by local DNS, not verified: {url}")
            elif code is None:
                dead.append(f"no answer from {url} ({error})")
                offline_hits += 1
            else:
                dead.append(f"HTTP {code} from {url}")
        if offline_hits == len(external) and external:
            print("external links:   network is down, skipped")
            warnings.extend(dead)
            dead = []
        else:
            problems.extend(dead)
            print(f"external links:   {len(external)} checked, {len(dead)} dead, "
                  f"{len(blocked)} bot-blocked (warning)")
        for url in blocked:
            warnings.append(f"bot-blocked, not verified: {url}")

    # 4. Profile README sync.
    if args.profile.exists():
        profile_projects = project_links(
            [(u, None) for _, u in markdown_links(args.profile.read_text())])
        only_portfolio = sorted(set(portfolio_projects) - set(profile_projects))
        only_profile = sorted(set(profile_projects) - set(portfolio_projects))
        for key in only_portfolio:
            problems.append(f"on the portfolio but not in the profile README: {portfolio_projects[key]}")
        for key in only_profile:
            problems.append(f"in the profile README but not on the portfolio: {profile_projects[key]}")
        print(f"profile README:   {len(profile_projects)} project links, "
              f"{len(only_portfolio)} missing there, {len(only_profile)} missing here")
    else:
        problems.append(f"could not read the profile README at {args.profile}")
        print(f"profile README:   not found at {args.profile}")

    # 5. Résumé project sync (every card is linked in the .tex, no stale links).
    if RESUME_TEX.exists():
        cards = CardLinks()
        cards.feed(INDEX.read_text())
        tex = RESUME_TEX.read_text()
        probe = re.findall(r"\\href\{([^}]+)\}|\\Project\{[^}]*\}\{([^}]+)\}", tex)
        resume_projects = project_links([(a or b, None) for a, b in probe])
        card_projects = project_links([(u, None) for u in cards.urls])
        missing_resume = sorted(set(card_projects) - set(resume_projects))
        stale_resume = sorted(set(resume_projects) - set(portfolio_projects))
        for key in missing_resume:
            problems.append(f"project on the portfolio but not linked in the resume: {card_projects[key]} "
                            f"(update {RESUME_TEX.relative_to(ROOT)}, rebuild the PDF, copy it to docs/)")
        for key in stale_resume:
            problems.append(f"project link in the resume but not on the portfolio: {resume_projects[key]}")
        print(f"resume projects:  {len(card_projects)} cards, {len(missing_resume)} missing from the resume, "
              f"{len(stale_resume)} stale")
    else:
        problems.append(f"could not read the resume source at {RESUME_TEX.relative_to(ROOT)}")
        print("resume projects:  source not found")

    # 6. Summary.
    for w in warnings:
        print(f"warning: {w}")
    for p in problems:
        print(f"FAIL: {p}")

    if problems:
        REPORT.write_text("\n".join(f"- {p}" for p in problems) + "\n")
        print(f"\nFAIL: {len(problems)} problem(s); report in {REPORT.name}")
        return 1
    print("\nPASS: links resolve and the project lists match")
    REPORT.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
