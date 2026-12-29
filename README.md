<!-- path: fastapi-in-14-days/README.md -->
# FastAPI in 14 Days: starter

This is where you start. Over 14 days you build **Workbase**, a project and task management API, from this almost
empty folder to a finished, tested and documented backend with FastAPI, SQLAlchemy, Alembic and SQLite.

It is the project from the course **FastAPI in 14 Days** by GrowTechSkill.

## What you need

A bash terminal with **Python 3.13 or newer**, **Git** and **curl**. On Windows, that's WSL (Ubuntu 26.04).

Module 00, Lecture 2 walks through the setup step by step.

## Set up (once)

Make a course folder in your Linux home, open it in VS Code, and run these in its terminal:

```bash
mkdir -p ~/fastapi-in-14-days && cd ~/fastapi-in-14-days
git init -b starter
git remote add -t starter origin https://github.com/GhostyRex/fastapi-14-days.git
git fetch origin
git switch starter
bash setup.sh
```

The four git commands bring this starter, and only the starter, into the folder. `setup.sh` checks your Python
and curl, creates a virtual environment in `.venv`, and installs every package the course uses at its pinned
version. It is safe to run again. It ends with `FastAPI 0.166.0 and pytest 9.2.0 are ready` and `Setup complete.`

Check it works with the tiny app in `check_server.py`. In one terminal, start it (it keeps running):

```bash
source .venv/bin/activate
uvicorn check_server:app
```

In a second terminal, `curl -s http://127.0.0.1:8000/health` prints `{"setup":"ok"}`. Stop the server with Ctrl+C.

In every new terminal:

```bash
source .venv/bin/activate
```

VS Code's terminal already starts in the course folder.

## Each day

Follow the day's lectures. Each lecture ends with a **Validate** step: a command and the exact output to expect.
Your work stays in this folder. Git is only for downloading this starter: you never commit or push.

## Stuck, or fell behind?

`python catchup.py N` puts known-good code in place, as it stands at the end of day `N` (1 to 13). Your own code
is moved to `backups/` first, so nothing is lost, and the database is rebuilt to match. Then carry on with day `N + 1`.

```bash
python catchup.py 8     # you now have the end of Day 8: start Day 9
```

## What's here

| File | What it is |
| --- | --- |
| `setup.sh` | One-time setup: checks Python and curl, creates the virtual environment, installs the packages |
| `check_server.py` | A tiny app that proves the setup works: `uvicorn check_server:app`, then `curl -s http://127.0.0.1:8000/health` |
| `requirements.txt` | Every package the course uses, at exact versions |
| `catchup.py`, `catchup/` | Catch-up snapshots, one per day |
| `cheatsheets/` | One cheatsheet per lecture: keep it open while you practise. Start with `cheatsheets/README.md` |

Everything else, you build.
