#!/usr/bin/env bash
# path: fastapi-in-14-days/setup.sh
# Student setup for FastAPI in 14 Days. Safe to run again.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "== Checking your tools =="
case "$PWD" in
  /mnt/*)
    echo "ERROR: this folder is inside Windows ($PWD). That is slow and breaks file permissions."
    echo "Make the course folder in your Linux home (cd ~), and download the starter again there."
    exit 1 ;;
esac
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 was not found. This course needs Python 3.13 or newer."
  exit 1
fi
if ! python3 -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 13) else 1)"; then
  echo "ERROR: this course needs Python 3.13 or newer. Found: $(python3 --version)"
  exit 1
fi
if ! python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
  echo "ERROR: Python's venv module is missing, so the virtual environment can't be created."
  exit 1
fi
if ! command -v curl >/dev/null 2>&1; then
  echo "ERROR: curl was not found. The course uses it to call the API."
  exit 1
fi
echo "Found $(python3 --version) and $(curl --version | head -1 | cut -d' ' -f1,2)"

echo "== Creating or reusing .venv =="
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
  echo "Created .venv"
else
  echo "Reusing .venv"
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
python -c "import fastapi, pytest; print(f'FastAPI {fastapi.__version__} and pytest {pytest.__version__} are ready')"

echo
echo "Setup complete. In each new terminal, run:"
echo "    source .venv/bin/activate"
echo
echo "Then start Day 1."
