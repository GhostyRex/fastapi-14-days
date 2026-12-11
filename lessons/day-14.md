# Day 14: Documentation, README and the final check

**Today's working output:** an API that explains itself, a README that a stranger can follow, and a check that proves the committed project works from a clean clone.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

No new features today. Today is about making what you built **usable by other people**, which is what turns a project into a portfolio piece.

Run the server in one terminal and the Validate commands in a second terminal.

---

## Lecture 1: An API that explains itself (about 15 min)

FastAPI builds the documentation page (`/docs`) from your code, so every improvement to your code improves the docs. Four tools do most of the work:

- **App description**: a paragraph at the top of the docs explaining what the API is and how to start
- **Tag descriptions**: each group of endpoints gets a sentence of explanation
- **Summaries and descriptions** on endpoints: what each one does, in plain words
- **Examples** on request schemas: so "Try it out" is pre-filled with something realistic

Create `app/core/docs.py`:

<!-- file: app/core/docs.py -->
```python
DESCRIPTION = """Workbase is a small project and task management API: users, workspaces with roles, projects, tasks and comments.

**How to try it:** register with `POST /auth/register`, log in with `POST /auth/login`, then click **Authorize** and enter your email and password. Every endpoint except `/health`, registration and login needs a token.
"""

OPENAPI_TAGS = [
    {"name": "auth", "description": "Register and log in. With `/health`, the only public endpoints."},
    {"name": "users", "description": "The logged-in user's own profile."},
    {"name": "workspaces", "description": "Workspaces, their members and roles. Only members can see a workspace."},
    {"name": "projects", "description": "Projects inside a workspace."},
    {"name": "tasks", "description": "Tasks inside a project, with filtering, sorting and pagination."},
    {"name": "comments", "description": "Discussion on a task."},
    {"name": "activity", "description": "A workspace's activity log, newest first."},
    {"name": "health", "description": "Is the service up?"},
]
```

Replace `app/main.py`. The app gets its description and tags, and `/health` gets a tag of its own:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.cors import add_cors
from app.core.docs import DESCRIPTION, OPENAPI_TAGS
from app.core.errors import register_error_handlers
from app.core.logging_config import add_request_logging, configure_logging
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
)
register_error_handlers(app)
add_request_logging(app)
add_cors(app, settings.cors_origins)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)
app.include_router(activity.router, dependencies=protected)


@app.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Document the two public auth endpoints properly. Replace `app/routers/auth.py` (the code is the same, the decorators say more):

<!-- file: app/routers/auth.py -->
```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.dependencies import DbSession
from app.models.user import User
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserRead,
    summary="Register a new user",
    description="Creates an account. The email is stored in lowercase and the password only as a hash.",
    responses={409: {"description": "That email is already registered"}},
)
def register(data: UserCreate, db: DbSession):
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from None
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=Token,
    summary="Log in and get an access token",
    description="Send your email as `username`, with your password, as a form. Use the token as `Authorization: Bearer <token>`.",
    responses={401: {"description": "Wrong email or password"}},
)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    user = db.scalars(select(User).where(User.email == form.username.lower())).first()
    password_ok = verify_password(form.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id))
```

Give the registration form a realistic example. Replace `app/schemas/user.py`:

<!-- file: app/schemas/user.py -->
```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}
            ]
        }
    )

    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class UserUpdate(BaseModel):
    full_name: str = Field(default=None, min_length=1, max_length=100)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
```

**Validate** (restart the server first)
```bash
curl -s http://127.0.0.1:8000/openapi.json | python -c 'import sys, json; s = json.load(sys.stdin); print(s["info"]["description"][:25]); print([t["name"] for t in s["tags"]]); print(s["paths"]["/auth/register"]["post"]["summary"]); print(s["components"]["schemas"]["UserCreate"]["examples"][0]["email"])'
```
Expected, one per line:
```
Workbase is a small proje
['auth', 'users', 'workspaces', 'projects', 'tasks', 'comments', 'activity', 'health']
Register a new user
ana@example.com
```
Now open `/docs` and look: the description at the top, a described group per tag, and "Try it out" on registration pre-filled with Ana's details.

**Recap**
1. Where does the text on `/docs` come from? Which files would you edit to change it?
2. Why give examples on request schemas?
3. Who is the reader of your API docs?

**Try it:** change the `/health` summary, restart the server, and find the change in `/docs`.

---

## Lecture 2: Docs that tell the truth, and tests that keep them honest (about 15 min)

Open `/docs` and look at any endpoint's **422** response. It describes the Day 3 shape, `{"detail": [...]}`. But since Day 10 the API returns `{"error": {...}}`. **The docs lie.** A front-end developer reading them would write the wrong code.

Documentation is code too: it can be wrong, and it can be tested. First we correct the schema FastAPI publishes. Replace `app/core/docs.py`:

<!-- file: app/core/docs.py -->
```python
from fastapi import FastAPI

DESCRIPTION = """Workbase is a small project and task management API: users, workspaces with roles, projects, tasks and comments.

**How to try it:** register with `POST /auth/register`, log in with `POST /auth/login`, then click **Authorize** and enter your email and password. Every endpoint except `/health`, registration and login needs a token.
"""

OPENAPI_TAGS = [
    {"name": "auth", "description": "Register and log in. With `/health`, the only public endpoints."},
    {"name": "users", "description": "The logged-in user's own profile."},
    {"name": "workspaces", "description": "Workspaces, their members and roles. Only members can see a workspace."},
    {"name": "projects", "description": "Projects inside a workspace."},
    {"name": "tasks", "description": "Tasks inside a project, with filtering, sorting and pagination."},
    {"name": "comments", "description": "Discussion on a task."},
    {"name": "activity", "description": "A workspace's activity log, newest first."},
    {"name": "health", "description": "Is the service up?"},
]

# The shape of every error this API returns (see app/core/errors.py).
ERROR_SCHEMA = {
    "title": "ErrorResponse",
    "type": "object",
    "properties": {
        "error": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "examples": ["validation_error"]},
                "message": {"type": "string", "examples": ["Request validation failed"]},
                "details": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"field": {"type": "string"}, "message": {"type": "string"}},
                    },
                },
            },
            "required": ["code", "message"],
        }
    },
    "required": ["error"],
}


def customize_openapi(app: FastAPI) -> None:
    """Replace FastAPI's built-in 422 schema with the error format this API really uses."""
    original = app.openapi

    def custom_openapi():
        schema = original()
        schemas = schema.get("components", {}).get("schemas", {})
        if "HTTPValidationError" in schemas:
            schemas["HTTPValidationError"] = ERROR_SCHEMA
        return schema

    app.openapi = custom_openapi
```

Replace `app/main.py` to apply it:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.cors import add_cors
from app.core.docs import DESCRIPTION, OPENAPI_TAGS, customize_openapi
from app.core.errors import register_error_handlers
from app.core.logging_config import add_request_logging, configure_logging
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
)
register_error_handlers(app)
customize_openapi(app)
add_request_logging(app)
add_cors(app, settings.cors_origins)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)
app.include_router(activity.router, dependencies=protected)


@app.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Now tests that fail when the docs and the API drift apart. Create `tests/test_openapi.py`:

<!-- file: tests/test_openapi.py -->
```python
METHODS = {"get", "post", "put", "patch", "delete"}


def _schema(client):
    return client.get("/openapi.json").json()


def _operations(schema):
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if method in METHODS:
                yield path, method, operation


def test_the_api_is_described(client):
    assert "Workbase" in _schema(client)["info"]["description"]


def test_every_endpoint_has_a_tag(client):
    for path, method, operation in _operations(_schema(client)):
        assert operation.get("tags"), f"{method.upper()} {path} has no tag"


def test_every_tag_in_use_is_documented(client):
    schema = _schema(client)
    documented = {tag["name"] for tag in schema["tags"]}
    used = {tag for _, _, operation in _operations(schema) for tag in operation["tags"]}
    assert used <= documented


def test_the_422_docs_match_the_real_error_format(client):
    error = _schema(client)["components"]["schemas"]["HTTPValidationError"]
    assert list(error["properties"]) == ["error"]


def test_registration_has_an_example(client):
    user_create = _schema(client)["components"]["schemas"]["UserCreate"]
    assert user_create["examples"][0]["email"] == "ana@example.com"
```

**Validate**
```bash
curl -s http://127.0.0.1:8000/openapi.json | python -c 'import sys, json; s = json.load(sys.stdin); print(sorted(s["components"]["schemas"]["HTTPValidationError"]["properties"]))'
python -m pytest -q
```
Expected: `['error']`, and a final test line starting with `99 passed`. (Restart the server before the first command.)

**Recap**
1. Why is a wrong doc worse than a missing doc?
2. How does `test_every_tag_in_use_is_documented` catch a forgotten tag the next time someone adds a router?
3. What is the weakness of tests like these? (Hint: what do they not check?)

**Try it:** add `tags=["misc"]` to one endpoint without declaring `misc` in `OPENAPI_TAGS`, and see which test fails. Then undo.

---

## Lecture 3: A README that a stranger can follow (about 20 min)

A README is the first thing anyone sees: a hiring manager, a teammate, you in six months. It answers four questions, in this order: **what is it, how do I run it, how do I use it, how does it work.**

Write instructions as **commands someone can copy**, in the exact order they must run. Then test that they work (Lecture 4). A README nobody has followed is a guess.

Replace `README.md`:

<!-- file: README.md -->
````markdown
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

- Python 3.11 or newer
- Git

## Quick start

```bash
git clone <repository-url> workbase-api
cd workbase-api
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

Settings come from environment variables, or from a `.env` file. `.env.example` lists them all. The real `.env` is never committed.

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
lessons/             the course lesson notes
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
````

Two more tests keep the README honest. Create `tests/test_readme.py`:

<!-- file: tests/test_readme.py -->
```python
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()


def test_readme_documents_every_setting():
    lines = (ROOT / ".env.example").read_text().splitlines()
    names = [line.split("=")[0] for line in lines if "=" in line]
    assert [name for name in names if f"`{name}`" not in README] == []


def test_readme_lists_every_endpoint(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert [path for path in paths if f"`{path}`" not in README] == []
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `101 passed`. If you add an endpoint or a setting and forget the README, the suite fails.

**Recap**
1. What are the four questions a README answers, and in which order?
2. Why do the two README tests exist?
3. Why is `.env.example` committed but `.env` is not?

**Try it:** add a fake variable `DEMO=1` to `.env.example` and run the tests. Then undo.

---

## Lecture 4: The final check, from a clean clone (about 12 min)

"It works on my machine" is the most common sentence in software. Your machine has files nobody else has: your `.venv`, your `.env`, your database, packages you installed by hand. **A clean clone has none of that.** If the project runs from a clean clone, following only the README, it works for everyone.

This script does exactly that, in a temporary folder: it clones the **committed** project, creates a virtual environment, installs the requirements, configures a secret key, builds the database, runs the tests, starts the server and calls it. Create `scripts/verify-clean-clone.sh`:

<!-- file: scripts/verify-clean-clone.sh -->
```bash
#!/usr/bin/env bash
# Checks that the COMMITTED project works from a clean clone, following the README steps.
# Run from inside the repository:  bash scripts/verify-clean-clone.sh
set -euo pipefail

say() { printf '\n==> %s\n' "$*"; }

SOURCE="$(git rev-parse --show-toplevel)"
WORK="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

if [ -n "$(git status --porcelain)" ]; then
  echo "Note: you have uncommitted changes. This check only tests what is committed."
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
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')|" .env

say "4. Database"
alembic upgrade head

say "5. Tests"
python -m pytest -q

say "6. Start the server and call it"
uvicorn app.main:app --port 8899 > "$WORK/server.log" 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 40); do
  curl -sf http://127.0.0.1:8899/health > /dev/null 2>&1 && break
  sleep 0.5
done
curl -sf http://127.0.0.1:8899/health
echo
curl -sf http://127.0.0.1:8899/docs > /dev/null && echo "docs reachable"

say "Clean clone check passed"
```

You must **commit first**, because the script tests what is committed, not what is on your disk:

```bash
git add -A && git commit -m "Day 14: documentation and README"
bash scripts/verify-clean-clone.sh
```

**Validate**
Expected: the six numbered steps, `{"status":"ok"}`, `docs reachable`, and the last line `==> Clean clone check passed`. It takes a minute or two, because it installs everything from scratch.

If a step fails, the project **depends on something that is not committed**. That is exactly the bug this check exists to find. Typical causes: a file ignored by `.gitignore` that the app needs, a package missing from `requirements.txt`, or a README step that is out of order.

**Recap**
1. Why does the script clone the repository, instead of testing your own folder?
2. What does this check prove that `python -m pytest` on your machine does not?
3. If step 2 fails with a missing package, where is the bug?

**Try it:** delete one line from `requirements.txt`, commit, and run the check. See where it fails. Then restore the line.

---

## Lecture 5: Why SQLite is not our production database (about 10 min)

You have built a complete API. Before the Docker course, it is worth knowing exactly where it stops being enough, because that is what the next course changes.

**What SQLite does well:** zero setup, one file, fast for a single user, perfect for tests and small tools.

**Where it stops:**

- **One writer at a time.** A second writer waits, then fails.
- **One machine.** The database is a file on one disk. Two copies of the app cannot share it safely.
- **No network.** The app and the database cannot live in separate services.

You can see the first limit yourself. This starts a write in one connection and tries a second write at the same time:

**Validate**
```bash
python - <<'PY'
import sqlite3
a = sqlite3.connect("demo.db", timeout=1)
b = sqlite3.connect("demo.db", timeout=1)
a.execute("create table if not exists t (x)")
a.commit()
a.execute("begin immediate")
a.execute("insert into t values (1)")
try:
    b.execute("insert into t values (2)")
except sqlite3.OperationalError as error:
    print(error)
a.rollback()
PY
rm -f demo.db
```
Expected: `database is locked`.

**What you already did right**, which makes the next course easy:

| Decision | Why it helps |
| --- | --- |
| `DATABASE_URL` is a setting | Switching to PostgreSQL is a configuration change |
| All configuration comes from environment variables | A container can configure the app without editing files |
| `check_same_thread` is only set for SQLite | The code already knows other databases exist |
| The database is built by migrations | A new, empty PostgreSQL database becomes ready with one command |
| Logs go to the console | Containers collect logs from there |
| Models avoid database-specific types | The same tables work on PostgreSQL |

**In the next course (Docker in 7 Days)** you will put this exact application in a container, run it with a PostgreSQL container next to it using Docker Compose, and see why a separate database service exists.

**Recap**
1. Name two things that break if you run two copies of the app on one SQLite file.
2. Which earlier decision makes the PostgreSQL switch small?

**Try it:** list three things in your own project that a container would need from the outside (hint: look at `.env.example`).

---

## Daily exercise

Give **every** endpoint a short `summary` and a one-sentence `description`, in the decorator, like the two auth endpoints. Open `/docs` and read it top to bottom as if you had never seen the project. Fix anything unclear.

## Daily challenge

Give someone the repository link and **only the README**. Do not help them. Watch where they get stuck, and fix the README. Every place you had to explain something out loud is a missing line in the README.

## Done when (the final project requirements)

- The API runs with all the endpoints in the README
- SQLite and migrations: `alembic upgrade head` builds the database from empty
- Registration, login and token-protected endpoints work
- Workspace authorization enforces all seven rules
- Task lists filter, sort and paginate
- Every error uses the same shape
- At least 25 tests pass (you have about 100)
- `.env.example` and a pinned `requirements.txt` are committed, and no secret is
- The README has setup instructions, an endpoint overview and an architecture note
- `bash scripts/verify-clean-clone.sh` passes
- Your repository has the tags `day-01-complete` to `day-14-complete`. Finish today with `scripts/student-finish-day.sh 14`.
