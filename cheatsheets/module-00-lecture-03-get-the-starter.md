# Module 00, Lecture 03: Get the starter and learn the daily routine

*FastAPI in 14 Days · Module 00 · FastAPI 0.166.0 on Python 3.14 · Watch the lecture first, then keep this open while you practise.*

> Bring the starter into your course folder with four git commands, run the one setup command, and learn the daily routine and the catch-up command.

## Key ideas

- Every command is bash: WSL's Ubuntu terminal on Windows, your normal terminal on Ubuntu. Open your course folder, `fastapi-in-14-days`, in VS Code and run them in its terminal.
- `git init -b starter`, `git remote add -t starter origin https://github.com/GhostyRex/fastapi-14-days.git`, `git fetch origin` and `git switch starter` put the starter, and only the starter, in the folder.
- `bash setup.sh` creates `.venv`, installs every pinned package and runs the pre-flight. It is safe to run again.
- In every new terminal: go to the course folder and `source .venv/bin/activate`.
- A pre-flight line that says `FIX` names its fix.
- Each day ends with `git add -A && git commit -m 'Day N complete'`.
- `python catchup.py N` restores known-good code as at the end of day N and moves yours to `backups/` first.

## Commands

```bash
git init -b starter
git remote add -t starter origin https://github.com/GhostyRex/fastapi-14-days.git
git fetch origin
git switch starter
ls
bash setup.sh
git branch --show-current && python preflight.py | tail -1
deactivate 2>/dev/null; python3 preflight.py | grep FIX
```

## Recap

1. **What does setup.sh do?**
   It checks your Python, creates the virtual environment, installs the pinned packages and runs the pre-flight.
2. **What happens to your own code when you run catchup?**
   It's moved to the backups folder first, so nothing is lost.

## Try it

Leave the virtual environment with deactivate, and run the pre-flight with python three. Predict what it says.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
