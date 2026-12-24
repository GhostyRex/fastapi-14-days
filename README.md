# FastAPI in 14 Days: starter

This is where you start. Over 14 days you build **Workbase**, a project and task management API, from this almost
empty folder to a finished, tested and documented backend with FastAPI, SQLAlchemy, Alembic and SQLite.

It is the project from the course **FastAPI in 14 Days** by GrowTechSkill.

## What you need

- **Ubuntu 26.04.** On Windows, run it through WSL: in PowerShell, `wsl --install -d Ubuntu-26.04`.
- **Python 3.14**, which Ubuntu 26.04 already has, with Git and curl:

```bash
sudo apt update && sudo apt install -y git python3 python3-venv curl
```

Module 00, Lectures 2 and 3 walk through this step by step.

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

The four git commands bring this starter, and only the starter, into the folder. `setup.sh` checks your Python,
creates a virtual environment in `.venv`, installs every package the course uses at its pinned version, and runs
`preflight.py`. It is safe to run again. The last line should be `Ready for Day 1.`

In every new terminal:

```bash
cd ~/fastapi-in-14-days
source .venv/bin/activate
```

## Each day

Follow the day's lectures. Each lecture ends with a **Validate** step: a command and the exact output to expect.
When the day works, save it:

```bash
git add -A && git commit -m "Day 1 complete"
```

## Stuck, or fell behind?

`python catchup.py N` puts known-good code in place, as it stands at the end of day `N` (1 to 13). Your own code
is moved to `backups/` first, so nothing is lost, and the database is rebuilt to match. Then carry on with day `N + 1`.

```bash
python catchup.py 8     # you now have the end of Day 8: start Day 9
```

## What's here

| File | What it is |
| --- | --- |
| `setup.sh` | One-time setup: virtual environment, packages, pre-flight |
| `preflight.py` | Checks your computer is ready. Run it any time: `python preflight.py` |
| `requirements.txt` | Every package the course uses, at exact versions |
| `catchup.py`, `catchup/` | Catch-up snapshots, one per day |
| `cheatsheets/` | One cheatsheet per lecture: keep it open while you practise. Start with `cheatsheets/README.md` |

Everything else, you build.
