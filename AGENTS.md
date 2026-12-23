# KennedyJohnson.github.io

Personal portfolio: hand-written static HTML/CSS in `docs/` (`index.html`, `styles.css`, `images/`, `videos/`, résumé + capstone PDFs). No build step. Each project card links to a live site + repo; those projects are separate repos under `~/Documents/Github/`.

## Commands
- Checks (also CI): `cd ~/Documents/Github/KennedyJohnson.github.io && bash scripts/check.sh` — offline local-asset and profile-sync check; `python3 scripts/check_sync.py` also checks external links.
- Preview: `cd ~/Documents/Github/KennedyJohnson.github.io && python3 -m http.server 8000 -d docs` → http://localhost:8000
- Mobile check (before and after every `docs/` change): `cd ~/Documents/Github/KennedyJohnson.github.io && mobile-check docs`, then open the phone screenshot it names and crop a card to check text in images is readable.
- Résumé: edit `resume/Kennedy_Johnson_Resume.tex`, then `cd ~/Documents/Github/KennedyJohnson.github.io/resume && latexmk -pdf Kennedy_Johnson_Resume.tex && cp Kennedy_Johnson_Resume.pdf ../docs/` (build files are gitignored).
- Tests: `python3 scripts/check_sync.py` — local assets exist, external links answer, the portfolio's project links match the profile README, and the résumé links every project card (needs network; `--offline` skips the external requests). `.github/scripts/health.py` checks the live sites and their data freshness (needs network + `certifi`).
- Deploy: push to main (Pages serves `main` `/docs`).

## Rules
- Edit together: `styles.css` change → bump `styles.css?v=N` in `index.html`; replaced image/video → bump its `?v=N`; a `*-wide.webp` needs a `*-mobile.webp` in the same `<picture>` (`media="(max-width:600px)"`), rendered at 360px CSS width @2x so text stays legible.
- Card numbers are copied exactly from each project's README/live site, and kept in sync with the profile README (`~/Documents/Github/KennedyJohnson/README.md`).
- Every card image carries `width`/`height` from its real desktop file, so a missing or slow image keeps its box and the card layout cannot collapse; `img.card-img`/`.sub-img` also have a dark background. A `*-mobile.webp` keeps its own ratio once it loads.
- `docs/404.html` is the custom GitHub Pages 404 (Pages serves `docs/404.html` for unknown paths). It links with root-absolute URLs (`/styles.css`, `/#projects`) because Pages keeps the requested path in the address bar.
- New project: add it to `CHECKS` in `.github/scripts/health.py`, give the repo a description (weekly health check flags public repos without one), and add a bullet in the profile README. `scripts/check_sync.py` fails until the card's live site and repo link appear in both places.
- Résumé follows the projects: when a project is added, renamed, removed, or its card numbers change in `docs/index.html`, update `resume/Kennedy_Johnson_Resume.tex` in the same change (projects that don't get their own entry stay in the More projects line), copy names, URLs and numbers from the card or its README, then rebuild and copy `docs/Kennedy_Johnson_Resume.pdf`. `scripts/check_sync.py` fails when a card's title link is missing from the résumé or a résumé link is stale; CI does not rebuild the PDF, so commit the rebuilt one.
- Automation: `health.yml` (weekly) runs `health.py` (each live site loads, data files fresh) + lychee link check; failure opens a `stale-data` issue. `sync-check.yml` (on push to main + weekly) runs `scripts/check_sync.py`; failure opens or updates a "Portfolio sync check failed" issue.
- Gopher X Metro page views: `analytics.yml` (weekly, on merge, and on demand) writes total page views and visits since Sep 2026 from Cloudflare Web Analytics to `docs/data/analytics.json`, shown on the Gopher X Metro card. Bot commits this file; `git pull --rebase` first.
- Pages publishes `main` `/docs` directly, with no build step and no deploy gate: a push goes live as-is. The on-push sync check is the only automated guard — it fails and opens an issue when a local asset referenced by `index.html` is missing or the project links drift, but the page stays live until the next push fixes it. Run `python3 scripts/check_sync.py` before pushing anything that moves files.
- Secrets: none locally. `CF_API_TOKEN` is a GitHub Actions secret used only by `analytics.yml`.
- Custom domain: decided 2026-11-01 to stay on `kennedyjohnson.github.io` (a lapsed domain would break every résumé/LinkedIn link).
- If revisited: buy it, add `docs/CNAME`, point DNS at Pages, enable "Enforce HTTPS", then update `health.py` checks and résumé links.

Done when: `bash scripts/check.sh` passes, `mobile-check docs` passes, screenshot text is readable, cache-busters are bumped, and links in changed cards open the right live site/repo.
