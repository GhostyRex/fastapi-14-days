# Module 00, Lecture 02: Get the starter and set up

*FastAPI in 14 Days · Module 00 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Bring the starter into your course folder with four git commands, run the one setup command, and learn the daily routine and the catch-up command.

## Key ideas

- You need a bash terminal with Python 3.13 or newer, Git and curl. On Windows, that's WSL.
- Open your course folder, `fastapi-in-14-days`, in VS Code: its terminal starts in that folder.
- `git init -b starter`, `git remote add -t starter origin https://github.com/GhostyRex/fastapi-14-days.git`, `git fetch origin` and `git switch starter` put the starter, and only the starter, in the folder.
- Git ends there: four commands, once. You never commit or push; your work stays in the course folder.
- `bash setup.sh` checks Python and curl, creates `.venv` and installs every pinned package. It is safe to run again.
- If setup stops with an error, the error names the problem.
- In every new terminal: `source .venv/bin/activate`. Then `which python` ends in `.venv/bin/python`.
- `python catchup.py N` restores known-good code as at the end of day N and moves yours to `backups/` first.
- The proof: `uvicorn check_server:app` runs the starter's tiny app in its own terminal; `curl -s http://127.0.0.1:8000/health` in the other prints `{"setup":"ok"}`, and the server logs `"GET /health HTTP/1.1" 200 OK`. Stop it with Ctrl+C.

## Commands

```bash
git init -b starter
git remote add -t starter origin https://github.com/GhostyRex/fastapi-14-days.git
git fetch origin
git switch starter
bash setup.sh
source .venv/bin/activate
which python
```

### The proof: `check_server.py` (in the starter, you don't type it)

```python
# path: fastapi-in-14-days/check_server.py
"""A tiny app that proves the setup works."""
# FastAPI() makes a web app called app.
from fastapi import FastAPI

app = FastAPI()


# @app.get("/health") answers GET /health:
@app.get("/health")
def health():
    """Say that the setup works."""
    return {"setup": "ok"}
```

Terminal 1, the server (it keeps running):

```bash
source .venv/bin/activate
uvicorn check_server:app
```

Terminal 2:

```bash
curl -s http://127.0.0.1:8000/health
```

Back in terminal 1, the request is logged: `"GET /health HTTP/1.1" 200 OK`. Stop the server with Ctrl+C.

## Validate

```bash
curl -s http://127.0.0.1:8000/health
```

Expected:

```text
{"setup":"ok"}
```

## Recap

1. **What does setup.sh do?**
   It checks your Python and curl, creates the virtual environment, and installs the pinned packages.
2. **How did we prove the setup works?**
   Uvicorn ran check_server.py, curl asked it for slash health, it answered setup ok, and the server logged the request.

## Try it

Start the server again, and in the other terminal, ask for a path it doesn't have, slash hello. Predict the answer before you run it, then stop the server with Control C.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
