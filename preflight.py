#!/usr/bin/env python3
"""Check that this computer is ready for FastAPI in 14 Days.

Run it inside the virtual environment:  python preflight.py
Each line says OK or names one fix. It changes nothing.
"""

import importlib.metadata
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = (3, 14)
PORTS = (8000, 8001)


def pinned_packages():
    """Name and version of every line in requirements.txt."""
    pins = []
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, version = line.split("==")
            pins.append((name.split("[")[0], version))
    return pins


def port_is_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def git_setting(name):
    if not shutil.which("git"):
        return ""
    result = subprocess.run(["git", "config", "--global", name], capture_output=True, text=True)
    return result.stdout.strip()


def package_checks(in_venv):
    if not in_venv:
        yield False, "Packages are checked inside the .venv: activate it first (see above)"
        return
    missing = []
    for name, version in pinned_packages():
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            missing.append(f"{name} (not installed)")
            continue
        if installed != version:
            missing.append(f"{name} {installed}, expected {version}")
    yield not missing, (
        f"All {len(pinned_packages())} course packages at their pinned versions" if not missing
        else "Packages need fixing: " + "; ".join(missing) + ". Run: bash setup.sh"
    )


def checks():
    """Yield (ok, message) for each check."""
    found = ".".join(map(str, sys.version_info[:3]))
    yield sys.version_info[:2] == PYTHON, (
        f"Python {found}" if sys.version_info[:2] == PYTHON
        else f"Python {found}: this course uses 3.14. Install Ubuntu 26.04 (wsl --install -d Ubuntu-26.04)"
    )

    in_venv = sys.prefix != sys.base_prefix and Path(sys.prefix).resolve() == (ROOT / ".venv").resolve()
    yield in_venv, (
        "Running inside the project's .venv" if in_venv
        else "Not inside the project's .venv. Run: source .venv/bin/activate"
    )

    on_windows_drive = str(ROOT).startswith("/mnt/")
    yield not on_windows_drive, (
        f"Project folder {ROOT}" if not on_windows_drive
        else f"Project folder {ROOT} is inside Windows. Clone the course again from your Linux home (cd ~)"
    )

    yield from package_checks(in_venv)

    for tool, fix in (("git", "sudo apt install -y git"), ("curl", "sudo apt install -y curl")):
        yield bool(shutil.which(tool)), (f"{tool} found" if shutil.which(tool) else f"{tool} is missing. Run: {fix}")

    name, email = git_setting("user.name"), git_setting("user.email")
    yield bool(name and email), (
        f"Git knows you as {name} <{email}>" if name and email
        else 'Tell Git who you are: git config --global user.name "Your Name" '
             'and git config --global user.email "you@example.com"'
    )

    for port in PORTS:
        free = port_is_free(port)
        yield free, (
            f"Port {port} is free" if free
            else f"Port {port} is in use. Stop the program using it (often an old uvicorn: press Ctrl+C in its terminal)"
        )


def main():
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        good, bad = "OK  ", "FIX "
    else:
        good, bad = "\033[32mOK  \033[0m", "\033[31mFIX \033[0m"
    failures = 0
    for ok, message in checks():
        print((good if ok else bad) + message)
        failures += not ok
    print()
    if failures:
        print(f"{failures} thing(s) to fix. Fix them, then run: python preflight.py")
        return 1
    print("Ready." if (ROOT / "app").exists() else "Ready for Day 1.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
