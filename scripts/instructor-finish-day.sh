#!/usr/bin/env bash
# Instructor: finish a day of the reference build.
# Runs tests (if any), commits, tags checkpoint-day-NN and pushes.
# Usage: scripts/instructor-finish-day.sh <day 1-14>
set -euo pipefail

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

N="${1:-}"
[[ "$N" =~ ^[0-9]+$ ]] || fail "Usage: scripts/instructor-finish-day.sh <day 1-14>"
DAY="$(printf '%02d' "$((10#$N))")"

cd "$(git rev-parse --show-toplevel)"
[ "$(git branch --show-current)" = "main" ] || fail "Run this on the main branch."
[ -f "lessons/day-$DAY.md" ] || fail "Write lessons/day-$DAY.md first (objective, exercise, challenge, done-when)."

[ -f .venv/bin/activate ] && source .venv/bin/activate
if compgen -G "tests/test_*.py" >/dev/null; then
  python -m pytest -q
else
  echo "No tests yet (expected before Day 3)."
fi

git add -A
git commit -m "Day $DAY: complete" || echo "Nothing new to commit."
git tag -f "checkpoint-day-$DAY"
git push origin main
git push --force origin "checkpoint-day-$DAY"
echo "Day $DAY is tagged checkpoint-day-$DAY and pushed."
