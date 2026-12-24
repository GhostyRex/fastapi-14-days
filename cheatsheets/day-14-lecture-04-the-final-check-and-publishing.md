# Day 14, Lecture 4: The final check, from a clean clone, and publishing

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.14 · Watch the lecture first, then keep this open while you practise.*

> Prove the project works from a clean clone, following only the README, then publish it on your own GitHub.

## Key ideas

- `scripts/verify-clean-clone.sh` clones what's committed into a temporary folder and runs every README step.
- `set -euo pipefail` stops at the first failing command, unset variable or failure in a pipe.
- `trap cleanup EXIT` removes what the script made, even after a failure.
- Commit first: the check tests what's committed, not what's on your disk.
- `gh repo create workbase-api --public --source=. --remote=origin --push` publishes it. Never paste a token into a chat or a file.

## Commands

```bash
mkdir -p practice/day-14/04-the-final-check-and-publishing
python practice/day-14/04-the-final-check-and-publishing/example_d14_l04_01.py
python practice/day-14/04-the-final-check-and-publishing/example_d14_l04_02.py
python practice/day-14/04-the-final-check-and-publishing/set_e_bug.py
python practice/day-14/04-the-final-check-and-publishing/trap_bug.py
python practice/day-14/04-the-final-check-and-publishing/exercise_1_set_u.py
git add -A && git commit -q -m 'Day 14: documentation and README' && git log --oneline -1
bash scripts/verify-clean-clone.sh
sudo apt install -y gh
gh auth status
git remote rename origin course && git branch -m main
gh repo create workbase-api --public --source=. --remote=origin --push
git remote -v | grep origin | head -1
```

## Examples

### `example_d14_l04_01.py`: set -e: stop at the first failing command

```python
import subprocess

def bash(script: str) -> str:
    """Run script in bash; give its output."""
    # subprocess.run(cmd): run cmd, wait for it.
    done = subprocess.run(
        ["bash", "-c", script],
        capture_output=True, text=True,
    )
    return done.stdout

print(repr(bash("false; echo after")))

# set -e: stop at the first command that fails.
print(repr(bash("set -e; false; echo after")))
```

Output:

```text
'after\n'
''
```

after, then nothing. With set e, the script stops at the failure. Our check uses set e, u, o pipefail: stop on any failure, on an unset variable, and on a failure inside a pipe.

### `example_d14_l04_02.py`: trap ... EXIT: clean up, even after a failure

```python
import subprocess

def bash(script: str) -> str:
    """Run script in bash; give its output."""
    done = subprocess.run(
        ["bash", "-c", script],
        capture_output=True, text=True,
    )
    return done.stdout

# trap 'cmd' EXIT runs cmd as the script ends.
script = "trap 'echo cleaned up' EXIT"
script += "; echo working; false"
print(repr(bash(script)))
```

Output:

```text
'working\ncleaned up\n'
```

working, then cleaned up, even though the script ended with a failure. Our check removes its temporary folder, and stops its server, this way.

## Workbase: what this lecture adds

### `scripts/verify-clean-clone.sh`: as it stands at the end of this lecture

```bash
#!/usr/bin/env bash
# Checks that the COMMITTED project works from a clean clone, following the README steps.
# Run from inside the repository:  bash scripts/verify-clean-clone.sh
# set -euo pipefail: stop on any failure or unset variable.
set -euo pipefail
# say prints a numbered step:
say() { printf '\n==> %s\n' "$*"; }
SOURCE="$(git rev-parse --show-toplevel)"
# mktemp -d makes a new, empty temporary folder.
WORK="$(mktemp -d)"
SERVER_PID=""
# cleanup stops the server and deletes the folder:
cleanup() {
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT

if [ -n "$(git status --porcelain)" ]; then
  echo "Note: you have uncommitted changes."
  echo "This check only tests what is committed."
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
GEN="import secrets"
GEN="$GEN; print(secrets.token_urlsafe(32))"
KEY="$(python -c "$GEN")"
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$KEY|" .env
say "4. Database"
alembic upgrade head
say "5. Tests"
python -m pytest -q
say "6. Start the server and call it"
LOG="$WORK/server.log"
URL="http://127.0.0.1:8899"
# cmd & runs cmd in the background; $! is its id.
uvicorn app.main:app --port 8899 > "$LOG" 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 40); do
  curl -sf "$URL/health" > /dev/null 2>&1 && break
  sleep 0.5
done
curl -sf "$URL/health"
echo
curl -sf "$URL/docs" > /dev/null
echo "docs reachable"
say "Clean clone check passed"
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Set -e, or a failed step still ends in 'passed' | `True` | `script = "ls /no/such/folder 2> /dev/null"` | `script = "set -e; ls /no/such/folder 2> /dev/null"` |
| Trap cleanup EXIT: remove what the script made | `True` |  | `script += "; trap 'rm -rf $WORK' EXIT"` |

## Exercise

**set -u** (`exercise_1_set_u.py`)

- Given: a script that uses a variable nobody set
- Task: run echo $MISSING with set -u in bash, and print whether it failed
- Expected: `True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
import subprocess
result = subprocess.run(
    ["bash", "-c", "set -u; echo $MISSING"],
    capture_output=True,
)

# r.returncode: the exit code; 0 means it worked.
print(result.returncode != 0)
```

</details>

## Recap

1. **Why does the script clone the repository, instead of testing your own folder?**
   Your folder has things nobody else has. A clone has only what's committed.
2. **What does this check prove that python dash m pytest on your machine doesn't?**
   That the project works for someone else, from the README's steps alone.
3. **If step two fails with a missing package, where's the bug?**
   In requirements dot T X T.

## Try it

Delete one line from requirements dot T X T, commit, and run the check. See where it fails. Then restore the line, commit, and push.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
