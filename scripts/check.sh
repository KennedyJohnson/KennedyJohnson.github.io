#!/usr/bin/env bash
# Offline link and profile-sync check; CI runs this on every PR and weekly with external links.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = "--online" ]; then
  shift
  python3 scripts/check_sync.py "$@"
else
  python3 scripts/check_sync.py --offline "$@"
fi
