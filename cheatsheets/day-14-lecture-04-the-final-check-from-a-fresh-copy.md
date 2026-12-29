# Day 14, Lecture 4: The final check, from a fresh copy

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Prove the project works from a fresh copy, following only the README.

## Key ideas

- `scripts/check-fresh-copy.sh` copies the project into a temporary folder, without your `.venv`, `.env`, database and caches, and runs every README step there.
- `set -euo pipefail` stops at the first failing command, unset variable or failure in a pipe.
- `trap cleanup EXIT` removes what the script made, even after a failure.
- `tar` with `--exclude` copies a folder while leaving out what you name.
- A failing step means the project depends on something only your folder has: a setting missing from `.env.example`, a package missing from `requirements.txt`, or a README step out of order.

## Commands

```bash
mkdir -p practice/day-14/04-the-final-check-from-a-fresh-copy
python practice/day-14/04-the-final-check-from-a-fresh-copy/example_d14_l04_01.py
python practice/day-14/04-the-final-check-from-a-fresh-copy/example_d14_l04_02.py
python practice/day-14/04-the-final-check-from-a-fresh-copy/set_e_bug.py
python practice/day-14/04-the-final-check-from-a-fresh-copy/trap_bug.py
python practice/day-14/04-the-final-check-from-a-fresh-copy/exercise_1_set_u.py
bash scripts/check-fresh-copy.sh
```

## Examples

### `example_d14_l04_01.py`: set -e: stop at the first failing command

```python
# path: fastapi-in-14-days/practice/day-14/04-the-final-check-from-a-fresh-copy/example_d14_l04_01.py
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
# path: fastapi-in-14-days/practice/day-14/04-the-final-check-from-a-fresh-copy/example_d14_l04_02.py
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

### `scripts/check-fresh-copy.sh`: as it stands at the end of this lecture

```bash
#!/usr/bin/env bash
# path: fastapi-in-14-days/scripts/check-fresh-copy.sh
# Checks that the project works from a fresh copy, following the README steps.
# Run from inside the project:  bash scripts/check-fresh-copy.sh
# set -euo pipefail: stop on any failure or unset variable.
set -euo pipefail
# say prints a numbered step:
say() { printf '\n==> %s\n' "$*"; }
SOURCE="$(cd "$(dirname "$0")/.." && pwd)"
# mktemp -d makes a new, empty temporary folder.
WORK="$(mktemp -d)"
DEST="$WORK/workbase-api"
SERVER_PID=""
# cleanup stops the server and deletes the folder:
cleanup() {
  if [ -n "$SERVER_PID" ]; then
    kill "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT
say "1. Copy the project, without your own files"
SKIP=(--exclude=.venv --exclude=.env)
SKIP+=(--exclude=.git --exclude='*.db')
SKIP+=(--exclude=__pycache__ --exclude=backups)
SKIP+=(--exclude=htmlcov --exclude=.coverage)
SKIP+=(--exclude=.pytest_cache)
mkdir "$DEST"
cd "$SOURCE"
tar -cf - "${SKIP[@]}" . | tar -xf - -C "$DEST"
cd "$DEST"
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
say "Fresh copy check passed"
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Set -e, or a failed step still ends in 'passed' | `True` | `script = "ls /no/such/folder 2> /dev/null"` | `# path: fastapi-in-14-days/practice/day-14/04-the-final-check-from-a-fresh-copy/set_e_bug.py`<br>`script = "set -e; ls /no/such/folder 2> /dev/null"` |
| Trap cleanup EXIT: remove what the script made | `True` |  | `# path: fastapi-in-14-days/practice/day-14/04-the-final-check-from-a-fresh-copy/trap_bug.py`<br>`script += "; trap 'rm -rf $WORK' EXIT"` |

## Exercise

**set -u** (`exercise_1_set_u.py`)

- Given: a script that uses a variable nobody set
- Task: run echo $MISSING with set -u in bash, and print whether it failed
- Expected: `True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-14/04-the-final-check-from-a-fresh-copy/exercise_1_set_u.py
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

1. **Why does the script test a fresh copy, instead of your own folder?**
   Your folder has things nobody else has: your virtual environment, your .env, your database.
2. **What does this check prove that python dash m pytest on your machine doesn't?**
   That the project works for someone else, from the README's steps alone.
3. **If step two fails with a missing package, where's the bug?**
   In requirements dot T X T.

## Try it

Delete one line from requirements dot T X T, and run the check. See where it fails. Then restore the line.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
