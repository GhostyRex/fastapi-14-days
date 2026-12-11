#!/usr/bin/env bash
# Checks that the COMMITTED project works from a clean clone, following the README steps.
# Run from inside the repository:  bash scripts/verify-clean-clone.sh
set -euo pipefail

say() { printf '\n==> %s\n' "$*"; }

SOURCE="$(git rev-parse --show-toplevel)"
WORK="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

if [ -n "$(git status --porcelain)" ]; then
  echo "Note: you have uncommitted changes. This check only tests what is committed."
fi

say "1. Clone"
git clone -q "$SOURCE" "$WORK/workbase-api"
cd "$WORK/workbase-api"

say "2. Virtual environment and dependencies"
python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt

say "3. Configuration"
cp .env.example .env
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')|" .env

say "4. Database"
alembic upgrade head

say "5. Tests"
python -m pytest -q

say "6. Start the server and call it"
uvicorn app.main:app --port 8899 > "$WORK/server.log" 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 40); do
  curl -sf http://127.0.0.1:8899/health > /dev/null 2>&1 && break
  sleep 0.5
done
curl -sf http://127.0.0.1:8899/health
echo
curl -sf http://127.0.0.1:8899/docs > /dev/null && echo "docs reachable"

say "Clean clone check passed"
