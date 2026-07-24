#!/usr/bin/env bash
# scripts/ship.sh — single entry point to ship a feature:
#   gate (checks) -> commit + push -> deploy (migrate + serve)
#
# Usage: ./scripts/ship.sh "<commit message>" [staging|prod]
#
# The agent runs this after every completed, verified feature. Never ship red.
# See the `agent-ship` skill for the why.
set -euo pipefail

MSG="${1:-}"
TARGET="${2:-prod}"
if [ -z "$MSG" ]; then
  echo 'usage: ./scripts/ship.sh "<commit message>" [staging|prod]' >&2
  exit 2
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# ── project-specific: fill these in ──────────────────────────────────────────
run_gate() {
  # Run ALL checks; a non-zero exit blocks the ship.
  npm run check
}

migrate() {
  # Apply DB migrations to the given target (idempotent). No-op if none — but say so.
  local target="$1"
  echo "    no migrations configured"
}

serve() {
  # Build + update what's served at the target's host/domain.
  local target="$1"
  echo "    TODO: implement serve() for $target" >&2
  exit 1
}

VALID_TARGETS="prod" # add "staging" once it exists, e.g. "prod staging"
# ─────────────────────────────────────────────────────────────────────────────

case " $VALID_TARGETS " in
  *" $TARGET "*) ;;
  *) echo "unknown/unconfigured target: $TARGET (valid: $VALID_TARGETS)" >&2; exit 2 ;;
esac

echo "==> [1/3] Gate"
run_gate

echo "==> [2/3] Version control"
git add -A
if git diff --cached --quiet; then
  echo "    (no changes to commit — shipping current HEAD)"
else
  git commit -m "$MSG" \
    -m "Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
fi
git push origin "$(git rev-parse --abbrev-ref HEAD)"

echo "==> [3/3] Deploy -> $TARGET"
migrate "$TARGET"
serve "$TARGET"

echo "==> Shipped: $MSG ($TARGET)"
