# Day 14, Lecture 3: A README that a stranger can follow

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Write a README that answers what it is, how to run it, how to use it and how it works, and test that it stays complete.

## Key ideas

- Instructions are commands someone can copy, in the exact order they must run.
- A README test: every setting in `.env.example` appears in the README, in backticks.
- Only lines with an equals sign are settings: skip comments.
- `Path(__file__).resolve().parents[n]` finds files relative to this one: count the folders to the root.
- Another test checks that every endpoint path from the schema is listed.

## Commands

```bash
mkdir -p practice/day-14/03-a-readme-a-stranger-can-follow
python practice/day-14/03-a-readme-a-stranger-can-follow/example_d14_l03_01.py
python practice/day-14/03-a-readme-a-stranger-can-follow/example_d14_l03_02.py
truncate -s 0 README.md
python practice/day-14/03-a-readme-a-stranger-can-follow/names_bug.py
python practice/day-14/03-a-readme-a-stranger-can-follow/root_bug.py
python practice/day-14/03-a-readme-a-stranger-can-follow/exercise_1_sections.py
python -m pytest -q
```

## Examples

### `example_d14_l03_01.py`: a README test: every setting is documented

```python
# path: fastapi-in-14-days/practice/day-14/03-a-readme-a-stranger-can-follow/example_d14_l03_01.py
env_example = (
    "APP_NAME=Workbase\n"
    "LOG_LEVEL=INFO\n"
    "SECRET_KEY=change-me"
)
readme = "Set `APP_NAME` and `SECRET_KEY`."

# s.splitlines(): the lines of s, as a list.
lines = env_example.splitlines()
pairs = [line for line in lines if "=" in line]

# s.split("=")[0]: the text before the first "=".
names = [line.split("=")[0] for line in pairs]
missing = [
    n for n in names if f"`{n}`" not in readme
]
print(missing)
```

Output:

```text
['LOG_LEVEL']
```

LOG_LEVEL: the one setting the README forgot. A forgotten setting fails the suite.

### `example_d14_l03_02.py`: Path(__file__).resolve().parents: find files relative to this one

```python
# path: fastapi-in-14-days/practice/day-14/03-a-readme-a-stranger-can-follow/example_d14_l03_02.py
from pathlib import Path

# p.resolve(): p as a full path.
here = Path(__file__).resolve()

# p.parents[n]: the folder n + 1 levels up.
print(here.parent.name, here.parents[1].name)
print(here.parents[2].name)
```

Output:

```text
03-a-readme-a-stranger-can-follow day-14
practice
```

This lecture's folder, day fourteen, and practice. One more step up is the project's root. Workbase's README test sits in tests, so its root is one parent up.

## Workbase: what this lecture adds

### `README.md`: as it stands at the end of this lecture

```markdown
<!-- path: fastapi-in-14-days/README.md -->
# Workbase API
A small project and task management backend built with FastAPI, SQLAlchemy and SQLite. Users register, create workspaces, invite members with roles, and manage projects, tasks and comments.
It is the project from the course **FastAPI in 14 Days** by GrowTechSkill.
## What it does
- Registration and login with JWT tokens; passwords are stored only as Argon2 hashes
- Workspaces with `owner` and `member` roles
- Projects, tasks and comments, all scoped to a workspace
- Filtering, sorting and pagination on task lists
- One consistent error format, request logging, and a background activity log
- Interactive documentation at `/docs`
## Requirements
- Python 3.13 or newer
- curl, to try the API from a terminal
## Quick start
In the project folder:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')|" .env
alembic upgrade head
uvicorn app.main:app --reload
```
Then open <http://127.0.0.1:8000/docs>. Register a user with `POST /auth/register`, click **Authorize**, and try the other endpoints.
## Configuration
Settings come from environment variables, or from a `.env` file. `.env.example` lists them all. The real `.env` holds your secret key: it stays on your computer and is never shared.
| Variable | Meaning | Default |
| --- | --- | --- |
| `APP_NAME` | Name shown in the docs | `Workbase API` |
| `APP_VERSION` | Version shown in the docs | `0.1.0` |
| `DATABASE_URL` | Database address | `sqlite:///./workbase.db` |
| `SECRET_KEY` | Key that signs tokens. Required, at least 32 characters, never the placeholder | none |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | How long a login lasts | `30` |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` or `ERROR` | `INFO` |
| `CORS_ORIGINS` | Browser front ends allowed to call the API, as a JSON list | none |
## Running the tests
```bash
python -m pytest
python -m pytest --cov=app --cov-report=term-missing
```
The tests use their own temporary in-memory database and never touch `workbase.db`.
## API overview
Every endpoint except `/health`, `/auth/register` and `/auth/login` needs `Authorization: Bearer <token>`.
| Method | Path | Who | What it does |
| --- | --- | --- | --- |
| GET | `/health` | anyone | Is the service up |
| POST | `/auth/register` | anyone | Create an account |
| POST | `/auth/login` | anyone | Get an access token |
| GET | `/users/me` | user | Your profile |
| PATCH | `/users/me` | user | Change your name |
| POST | `/workspaces` | user | Create a workspace (you become its owner) |
| GET | `/workspaces` | user | Your workspaces |
| GET | `/workspaces/{workspace_id}` | member | One workspace, with its members |
| POST | `/workspaces/{workspace_id}/members` | owner | Add a member |
| DELETE | `/workspaces/{workspace_id}/members/{user_id}` | owner | Remove a member |
| GET | `/workspaces/{workspace_id}/activity` | member | The activity log |
| POST | `/workspaces/{workspace_id}/projects` | member | Create a project |
| GET | `/workspaces/{workspace_id}/projects` | member | List projects |
| GET | `/projects/{project_id}` | member | A project with its tasks |
| PATCH | `/projects/{project_id}` | member | Edit a project |
| DELETE | `/projects/{project_id}` | owner | Delete a project |
| POST | `/projects/{project_id}/tasks` | member | Create a task |
| GET | `/projects/{project_id}/tasks` | member | List tasks (filter, search, sort, page) |
| GET | `/tasks/{task_id}` | member | One task |
| PATCH | `/tasks/{task_id}` | member | Edit a task |
| DELETE | `/tasks/{task_id}` | member | Delete a task |
| POST | `/tasks/{task_id}/comments` | member | Comment on a task |
| GET | `/tasks/{task_id}/comments` | member | A task's comments |
Task lists accept `status`, `priority`, `assignee_id`, `q` (search the title), `sort` (`created_at`, `-created_at`, `due_date`, `-due_date`), `limit` (1 to 100) and `offset`. They return `{"items": [...], "total": N, "limit": L, "offset": O}`.
## Errors
Every error has the same shape:
```json
{"error": {"code": "not_found", "message": "Project not found"}}
```
Validation errors (`422`) add a `details` list naming each bad field.
## Project structure
```text
app/
  main.py            the app, wired together
  dependencies.py    who is logged in, and what they may reach
  routers/           the endpoints, one file per feature
  schemas/           what goes in and out of the API (Pydantic)
  models/            the database tables (SQLAlchemy)
  core/              settings, database, security, errors, logging, docs
alembic/             database migrations
tests/               one test file per feature
practice/            exercises typed during the course
scripts/             helper scripts
```
## How it works
- **Thin routes.** A route function does one thing. Parsing, validation, login and permission checks happen before it runs, in dependencies.
- **Authorization by scoping.** Every lookup includes the logged-in user's membership, so something outside your workspaces is simply not found (`404`), and nobody learns that it exists.
- **Roles.** Members can create and edit projects, tasks and comments. Only owners can add or remove members and delete projects. A workspace always keeps at least one owner.
- **Migrations.** The database structure is built and changed only by Alembic: `alembic upgrade head`.
- **Background work.** Activity entries are written after the response is sent, in their own database session.
## Why SQLite is not our production database
SQLite is perfect for learning and for small tools: it is a single file with nothing to install. For a real deployment it has limits:
- It allows **one writer at a time**. Under many users, writes queue up or fail with `database is locked`.
- The database is **a file on one machine**. You cannot run two copies of the app against it, and the file lives and dies with the machine (or container).
- It has no network access, so the app and database cannot be separate services.
That is why `DATABASE_URL` is a setting: moving to PostgreSQL is a configuration change, and the next course does it with Docker.
## Troubleshooting
| Problem | Fix |
| --- | --- |
| `Set a real SECRET_KEY in .env` | Run the `sed` command from the quick start |
| `no such table` | Run `alembic upgrade head` |
| `401 Not authenticated` | Log in, then click **Authorize** in `/docs` |
| Tests are slow | Run `python -m pytest --durations=5` and look at the top of the list |

```

### `tests/test_readme.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_readme.py
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()

def test_readme_documents_every_setting():
    lines = (
        (ROOT / ".env.example")
        .read_text()
        .splitlines()
    )
    names = [
        line.split("=")[0]

        for line in lines

        if "=" in line
    ]
    assert [
        name

        for name in names

        if f"`{name}`" not in README
    ] == []

def test_readme_lists_every_endpoint(client):
    paths = client.get("/openapi.json").json()[
        "paths"
    ]
    assert [
        path

        for path in paths

        if f"`{path}`" not in README
    ] == []
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
........................................................................ [ 71%]
.............................                                            [100%]
101 passed in 4.52s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Only lines with an equals sign are settings | `exit code 1` | `pairs = lines` | `# path: fastapi-in-14-days/practice/day-14/03-a-readme-a-stranger-can-follow/names_bug.py`<br>`pairs = [x for x in lines if "=" in x]` |
| Count the folders between this file and the root | `FileNotFoundError: [Errno 2] No such file or directory: 'practice/day-14/03-a-readme-a-str` | `ROOT = Path(__file__).resolve().parent` | `# path: fastapi-in-14-days/practice/day-14/03-a-readme-a-stranger-can-follow/root_bug.py`<br>`ROOT = Path(__file__).resolve().parents[3]` |

## Exercise

**Count the sections** (`exercise_1_sections.py`)

- Given: the project's README.md
- Task: find it from this file, and print how many lines start with two hashes and a space
- Expected: `11` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-14/03-a-readme-a-stranger-can-follow/exercise_1_sections.py
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
readme = (ROOT / "README.md").read_text()
lines = readme.splitlines()
heads = [x for x in lines if x.startswith("## ")]
print(len(heads))
```

</details>

## Recap

1. **What are the four questions a README answers, and in which order?**
   What is it, how do I run it, how do I use it, and how does it work.
2. **Why do the two README tests exist?**
   So the README can't silently fall behind the code.
3. **Why does .env.example go with the project, but .env does not?**
   The example shows which settings exist. .env holds your real secret key.

## Try it

Add a fake setting, DEMO equals one, to .env.example, and run the tests. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
