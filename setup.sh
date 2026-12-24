#!/usr/bin/env bash
# Student setup for FastAPI in 14 Days. Safe to run again.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "== Checking Python =="
case "$PWD" in
  /mnt/*)
    echo "ERROR: this folder is inside Windows ($PWD). That is slow and breaks file permissions."
    echo "Run: cd ~   and clone the course again there."
    exit 1 ;;
esac
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 was not found. Run: sudo apt update && sudo apt install -y python3 python3-venv"
  exit 1
fi
if ! python3 -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 14) else 1)"; then
  echo "ERROR: this course uses Python 3.14. Found: $(python3 --version)"
  echo "Ubuntu 26.04 comes with Python 3.14. On Windows, open PowerShell and run:"
  echo "    wsl --install -d Ubuntu-26.04"
  echo "then open Ubuntu 26.04 from the Start menu, and clone the course there."
  exit 1
fi
if ! python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
  echo "ERROR: Python's venv package is missing. Run: sudo apt install -y python3-venv"
  exit 1
fi
echo "Found $(python3 --version)"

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
echo "Installed the course packages"

echo "== Running the pre-flight =="
python preflight.py

echo
echo "Setup complete. In each new terminal, run:"
echo "    cd ~/projects/workbase-api"
echo "    source .venv/bin/activate"
echo
echo "Then start Day 1."
