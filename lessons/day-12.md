# Day 12: Background tasks, logging and CORS

**Today's working output:** Workbase records an activity log in the background, logs every request, and lets a browser front end call it safely.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate that uses the server assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

---

## Lecture 1: Work that can wait, and the activity table (about 15 min)

Some work does not have to finish before you answer the client. Writing an activity entry ("Ana completed *Write spec*") is one of them: the client does not need to wait for it. FastAPI's `BackgroundTasks` runs a function **after the response has been sent**.

When are background tasks enough?

- **Enough:** short jobs, where losing one on a server crash is acceptable. Writing an audit line, sending a notification you can afford to miss.
- **Not enough:** long jobs, jobs that must survive a restart, jobs that need retries, or work that should happen on another machine. Then you want a real job queue (Celery, RQ, or a cloud queue). We will not build one in this course, but now you know when you need one.

First the table. Create `app/models/activity_log.py`:

<!-- file: app/models/activity_log.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ActivityLog(Base):
    __tablename__ = "activity_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(50))
    detail: Mapped[str | None] = mapped_column(String(200), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

Replace `app/models/__init__.py`:

<!-- file: app/models/__init__.py -->
```python
from app.models.activity_log import ActivityLog  # noqa: F401
from app.models.comment import Comment  # noqa: F401
from app.models.membership import Membership  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.task import Task  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.workspace import Workspace  # noqa: F401
```

Generate and apply the migration:

```bash
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m "create activity log table"
alembic upgrade head
```

**Validate**
```bash
python -c "from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))"
```
Expected: `['activity_log', 'alembic_version', 'comments', 'memberships', 'projects', 'tasks', 'users', 'workspaces']`.

**Recap**
1. Why does the client not need to wait for an activity entry to be written?
2. Name one job that does not belong in a background task.

**Try it:** open the migration and find the index it created on `workspace_id`.

---

## Lecture 2: Recording activity in the background (about 15 min)

A background function runs *after* the request is over, so it **cannot use the request's database session**: that session is already closed. It must open its own. We pass it a session factory, and in tests we can swap that factory for the test database, as we did with `get_db`.

Create `app/activity.py`:

<!-- file: app/activity.py -->
```python
import logging
from typing import Annotated

from fastapi import BackgroundTasks, Depends

from app.core.database import SessionLocal
from app.models.activity_log import ActivityLog

logger = logging.getLogger("workbase.activity")


def get_session_factory():
    return SessionLocal


def write_activity(session_factory, workspace_id: int, user_id: int, action: str, detail: str | None) -> None:
    """Runs after the response was sent, in its own session. A failure here must never crash anything."""
    try:
        with session_factory() as db:
            db.add(ActivityLog(workspace_id=workspace_id, user_id=user_id, action=action, detail=detail))
            db.commit()
    except Exception:
        logger.exception("Could not record activity %s", action)


class ActivityRecorder:
    def __init__(self, background: BackgroundTasks, session_factory) -> None:
        self.background = background
        self.session_factory = session_factory

    def record(self, workspace_id: int, user_id: int, action: str, detail: str | None = None) -> None:
        self.background.add_task(
            write_activity, self.session_factory, workspace_id, user_id, action, detail
        )


def get_recorder(
    background: BackgroundTasks, session_factory=Depends(get_session_factory)
) -> ActivityRecorder:
    return ActivityRecorder(background, session_factory)


RecorderDep = Annotated[ActivityRecorder, Depends(get_recorder)]
```

Create `app/schemas/activity.py`:

<!-- file: app/schemas/activity.py -->
```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    action: str
    detail: str | None = None
    created_at: datetime
```

Create `app/routers/activity.py`. Members of a workspace can read its activity, newest first, and it uses the pagination from Day 11:

<!-- file: app/routers/activity.py -->
```python
from fastapi import APIRouter
from sqlalchemy import select

from app.dependencies import DbSession, MemberDep
from app.models.activity_log import ActivityLog
from app.pagination import Page, PaginationDep, paginate
from app.schemas.activity import ActivityRead

router = APIRouter(tags=["activity"])


@router.get("/workspaces/{workspace_id}/activity", response_model=Page[ActivityRead])
def list_activity(membership: MemberDep, db: DbSession, page: PaginationDep):
    query = select(ActivityLog).where(ActivityLog.workspace_id == membership.workspace_id)
    return paginate(db, query.order_by(ActivityLog.id.desc()), page)
```

Replace `app/routers/tasks.py`. Two routes now record activity: creating a task, and the moment a task becomes `done`:

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activity import RecorderDep
from app.dependencies import CurrentUser, DbSession, ProjectDep, TaskDep
from app.models.membership import Membership
from app.models.task import Task
from app.pagination import Page, PaginationDep, paginate
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate
from app.task_filters import TaskFiltersDep

router = APIRouter(tags=["tasks"])


def _check_assignee(db: Session, workspace_id: int, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    is_member = db.scalars(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == assignee_id
        )
    ).first()
    if is_member is None:
        raise HTTPException(status_code=422, detail="Assignee must be a member of the workspace")


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)
def create_task(
    data: TaskCreate, project: ProjectDep, user: CurrentUser, db: DbSession, recorder: RecorderDep
):
    _check_assignee(db, project.workspace_id, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    recorder.record(project.workspace_id, user.id, "task.created", task.title)
    return task


@router.get("/projects/{project_id}/tasks", response_model=Page[TaskRead])
def list_tasks(
    project: ProjectDep, db: DbSession, filters: TaskFiltersDep, page: PaginationDep
):
    query = filters.apply(select(Task).where(Task.project_id == project.id))
    return paginate(db, query, page)


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task: TaskDep):
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    data: TaskUpdate, task: TaskDep, user: CurrentUser, db: DbSession, recorder: RecorderDep
):
    workspace_id = task.project.workspace_id
    _check_assignee(db, workspace_id, data.assignee_id)
    just_completed = data.status == TaskStatus.done and task.status != TaskStatus.done
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    if just_completed:
        recorder.record(workspace_id, user.id, "task.completed", task.title)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task: TaskDep, db: DbSession) -> None:
    db.delete(task)
    db.commit()
```

Replace `app/main.py` to include the activity router:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

app = FastAPI(title=settings.app_name, version=settings.app_version)
register_error_handlers(app)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)
app.include_router(activity.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Replace `scripts/dev-users.sh` with a version that adds one helper, `activity_summary`:

<!-- file: scripts/dev-users.sh -->
```bash
# Usage: source scripts/dev-users.sh
# Registers ana, bob and carol (if they do not exist yet), logs them in, and sets $ANA, $BOB and $CAROL.
# On an empty database they get ids 1, 2 and 3.
BASE=${BASE:-http://127.0.0.1:8000}

for who in ana bob carol; do
  curl -s -o /dev/null -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
    -d "{\"email\": \"$who@example.com\", \"full_name\": \"$who\", \"password\": \"s3cret-pass\"}"
done

login() {
  curl -s -X POST "$BASE/auth/login" -d "username=$1@example.com&password=s3cret-pass" \
    | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])'
}
ANA=$(login ana)
BOB=$(login bob)
CAROL=$(login carol)

# Usage: call <token> <METHOD> <path> [json-body]
# Prints the response body, then the HTTP status code on its own line.
call() {
  local token=$1 method=$2 path=$3 body=${4:-}
  if [ -n "$body" ]; then
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" \
      -H "Authorization: Bearer $token" -H "Content-Type: application/json" -d "$body"
  else
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" -H "Authorization: Bearer $token"
  fi
}

# Usage: page_summary <token> <path>
# Prints "total=<n> titles=<title,title,...>" for a page of tasks.
page_summary() {
  curl -s "$BASE$2" -H "Authorization: Bearer $1" | python -c 'import sys, json; d = json.load(sys.stdin); print("total=%s titles=%s" % (d["total"], ",".join(t["title"] for t in d["items"])))'
}

# Usage: activity_summary <token> <path>
# Prints "total=<n> actions=<action:detail,...>" for a page of activity.
activity_summary() {
  curl -s "$BASE$2" -H "Authorization: Bearer $1" | python -c 'import sys, json; d = json.load(sys.stdin); print("total=%s actions=%s" % (d["total"], ",".join("%s:%s" % (a["action"], a["detail"]) for a in d["items"])))'
}

# Usage: seed_tasks   (on an empty database)
# Creates workspace 1 (Ana owner, Bob member), project 1 and four tasks. Task 3 is assigned to Bob.
seed_tasks() {
  call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
  call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}' > /dev/null
  call $ANA POST /workspaces/1/projects '{"name": "Alpha"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Write spec", "priority": "high", "due_date": "2030-03-01"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Fix login bug", "due_date": "2030-01-01"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Deploy", "status": "done", "priority": "high"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Review login page", "priority": "low", "due_date": "2030-02-01"}' > /dev/null
  call $ANA PATCH /tasks/3 '{"assignee_id": 2}' > /dev/null
}
```

**Validate** (empty database, server running)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
call $ANA POST /workspaces/1/projects '{"name": "Alpha"}' > /dev/null
call $ANA POST /projects/1/tasks '{"title": "Write spec"}' > /dev/null
call $ANA PATCH /tasks/1 '{"status": "in_progress"}' > /dev/null
call $ANA PATCH /tasks/1 '{"status": "done"}' > /dev/null
sleep 1
activity_summary $ANA /workspaces/1/activity
call $CAROL GET /workspaces/1/activity | tail -1
```
Expected:
- `total=2 actions=task.completed:Write spec,task.created:Write spec`: newest first. Moving to `in_progress` was not recorded, because we only record what matters.
- `404`: Carol is not a member

The `sleep 1` matters. The entry is written *after* the response, so reading it a few milliseconds too early can miss it. That is the price of background work, and it is fine for an activity feed.

**Recap**
1. Why does `write_activity` open its own session instead of using the request's?
2. Why is the body of `write_activity` wrapped in `try/except`?
3. Why do we only record when a task *becomes* `done`, not on every update?

**Try it:** complete the same task twice. How many `task.completed` entries do you get?

---

## Lecture 3: Logging (about 12 min)

`print` does not scale. **Logging** gives you levels (`DEBUG`, `INFO`, `WARNING`, `ERROR`), a consistent format with a timestamp, and the ability to turn detail up or down with a setting.

One rule above all: **never log secrets.** No passwords, no tokens, no full request bodies. We log the method, the path (without the query string) and the result.

Add a setting. Replace `app/core/config.py`:

<!-- file: app/core/config.py -->
```python
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 30
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("secret_key")
    @classmethod
    def reject_placeholder(cls, value: str) -> str:
        if value.startswith("change-me"):
            raise ValueError("Set a real SECRET_KEY in .env (see the Day 8 lesson)")
        return value


settings = Settings()
```

Replace `.env.example` (your own `.env` does not need to change, because `LOG_LEVEL` has a default):

<!-- file: .env.example -->
```
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
SECRET_KEY=change-me-then-generate-a-real-key-with-the-command-in-the-lesson
ACCESS_TOKEN_EXPIRE_MINUTES=30
LOG_LEVEL=INFO
```

Create `app/core/logging_config.py`. It sets up the format once, and adds a small middleware that logs each request with how long it took:

<!-- file: app/core/logging_config.py -->
```python
import logging
import logging.config
import time

from fastapi import FastAPI, Request

request_logger = logging.getLogger("workbase.requests")


def configure_logging(level: str = "INFO") -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}
            },
            "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "default"}},
            "root": {"level": level, "handlers": ["console"]},
        }
    )


def add_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        request_logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response
```

Replace `app/main.py`:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging_config import add_request_logging, configure_logging
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

configure_logging(settings.log_level)

app = FastAPI(title=settings.app_name, version=settings.app_version)
register_error_handlers(app)
add_request_logging(app)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)
app.include_router(activity.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate** (restart the server so the logging is configured, then, in the second terminal:)
```bash
curl -s http://127.0.0.1:8000/health
curl -s -o /dev/null http://127.0.0.1:8000/workspaces
```
Expected in the **server terminal**, two lines like these (the time and the milliseconds will differ):
```
2026-12-10 12:00:00,123 INFO workbase.requests: GET /health -> 200 (1.2 ms)
2026-12-10 12:00:00,456 INFO workbase.requests: GET /workspaces -> 401 (0.8 ms)
```
Uvicorn also prints its own access lines. You can silence those with `uvicorn app.main:app --no-access-log` if you prefer ours.

**Recap**
1. Why log the path but not the query string or the body?
2. What does `LOG_LEVEL=WARNING` change?
3. Why is it better to configure logging once than to call `print` where you need it?

**Try it:** set `LOG_LEVEL=WARNING` in `.env`, restart, and make a request. The request lines disappear. Then set it back to `INFO`.

---

## Lecture 4: CORS (about 10 min)

A web page served from `http://localhost:3000` that calls your API at `http://localhost:8000` is making a **cross-origin** request. **Browsers block it** unless your API says it is allowed. That rule is **CORS**.

Three things to understand:

1. CORS is enforced by **browsers**. `curl`, Postman and other servers ignore it. It is not a security wall for your API (your tokens are), it protects users from malicious *web pages*.
2. Before some requests, the browser sends a **preflight**: an `OPTIONS` request asking "may I?". Your API answers with `Access-Control-Allow-*` headers.
3. Never allow every origin (`*`) on an API that serves real users. Allow only the front ends you control. We use tokens in the `Authorization` header, not cookies, so we do not need to allow credentials.

The list of allowed origins is a setting, empty by default (no browser front end allowed). Replace `app/core/config.py`:

<!-- file: app/core/config.py -->
```python
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 30
    log_level: str = "INFO"
    cors_origins: list[str] = []

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("secret_key")
    @classmethod
    def reject_placeholder(cls, value: str) -> str:
        if value.startswith("change-me"):
            raise ValueError("Set a real SECRET_KEY in .env (see the Day 8 lesson)")
        return value


settings = Settings()
```

Replace `.env.example`. A list in an environment variable is written as JSON:

<!-- file: .env.example -->
```
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
SECRET_KEY=change-me-then-generate-a-real-key-with-the-command-in-the-lesson
ACCESS_TOKEN_EXPIRE_MINUTES=30
LOG_LEVEL=INFO
CORS_ORIGINS=["http://localhost:3000"]
```

Create `app/core/cors.py`:

<!-- file: app/core/cors.py -->
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def add_cors(app: FastAPI, origins: list[str]) -> None:
    if not origins:
        return  # no browser front end allowed
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
```

Replace `app/main.py`. CORS is added last, so it wraps everything and its headers appear on error responses too:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.cors import add_cors
from app.core.errors import register_error_handlers
from app.core.logging_config import add_request_logging, configure_logging
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

configure_logging(settings.log_level)

app = FastAPI(title=settings.app_name, version=settings.app_version)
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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate**: start the server with one allowed origin, set only for this run:
```bash
CORS_ORIGINS='["http://localhost:3000"]' uvicorn app.main:app
```
Then, in the second terminal, send a preflight from an allowed origin, and from a stranger:
```bash
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: GET" -H "Access-Control-Request-Headers: authorization" | grep -i access-control-allow-origin
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H "Origin: http://evil.example" -H "Access-Control-Request-Method: GET" | grep -i -c access-control-allow-origin
```
Expected: `access-control-allow-origin: http://localhost:3000`, and then `0` (the stranger gets no permission header at all).

**Recap**
1. Does CORS stop someone from calling your API with `curl`?
2. Why is the default an empty list?
3. What would be wrong with `allow_origins=["*"]` on an API with real users?

**Try it:** add `http://localhost:5173` to the list and repeat the first command with that origin.

---

## Lecture 5: Tests (about 15 min)

Background work, logs and CORS are all easy to break without noticing. Three small test files cover them.

Replace `tests/conftest.py`. The `client` fixture now also replaces the session factory, so background tasks write to the test database and never to `workbase.db`:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.activity import get_session_factory
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    session = sessionmaker(bind=engine, autoflush=False)()
    yield session
    session.close()


@pytest.fixture
def client(engine):
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: TestingSession
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_client(client, db):
    """Returns a function that creates a user and a client logged in as that user."""

    def _make(email, full_name="Test User"):
        user = User(email=email, full_name=full_name, hashed_password="not-used")
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def auth_client(make_client):
    return make_client("tester@example.com", "Tester")


@pytest.fixture
def workspace_id(auth_client):
    return auth_client.post("/workspaces", json={"name": "Acme"}).json()["id"]
```

Create `tests/test_activity.py`:

<!-- file: tests/test_activity.py -->
```python
def _make_task(client, workspace_id):
    project = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    project_id = project.json()["id"]
    return client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"}).json()["id"]


def _actions(client, workspace_id, query=""):
    response = client.get(f"/workspaces/{workspace_id}/activity{query}")
    return [(item["action"], item["detail"]) for item in response.json()["items"]]


def test_creating_a_task_records_activity(auth_client, workspace_id):
    _make_task(auth_client, workspace_id)
    assert _actions(auth_client, workspace_id) == [("task.created", "Write spec")]


def test_completing_a_task_records_activity(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    assert _actions(auth_client, workspace_id) == [
        ("task.completed", "Write spec"),
        ("task.created", "Write spec"),
    ]


def test_other_status_changes_are_not_recorded(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert _actions(auth_client, workspace_id) == [("task.created", "Write spec")]


def test_completing_twice_records_once(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    completed = [a for a in _actions(auth_client, workspace_id) if a[0] == "task.completed"]
    assert len(completed) == 1


def test_activity_is_paged(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    page = auth_client.get(f"/workspaces/{workspace_id}/activity?limit=1").json()
    assert (page["total"], len(page["items"])) == (2, 1)


def test_outsider_cannot_read_activity(make_client, workspace_id):
    carol = make_client("carol@example.com", "Carol")
    assert carol.get(f"/workspaces/{workspace_id}/activity").status_code == 404
```

Create `tests/test_logging_and_cors.py`. The CORS tests build a tiny app of their own, because the real app reads its origins once, at startup:

<!-- file: tests/test_logging_and_cors.py -->
```python
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.cors import add_cors


def test_requests_are_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="workbase.requests"):
        client.get("/health")
    assert any("GET /health -> 200" in record.getMessage() for record in caplog.records)


def _cors_client(origins):
    app = FastAPI()
    add_cors(app, origins)

    @app.get("/ping")
    def ping():
        return {"ok": True}

    return TestClient(app)


def test_cors_allows_a_configured_origin():
    client = _cors_client(["http://localhost:3000"])
    response = client.get("/ping", headers={"Origin": "http://localhost:3000"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_ignores_other_origins():
    client = _cors_client(["http://localhost:3000"])
    response = client.get("/ping", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_is_off_without_configured_origins():
    response = _cors_client([]).get("/ping", headers={"Origin": "http://localhost:3000"})
    assert "access-control-allow-origin" not in response.headers
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `78 passed`.

**Recap**
1. Why must the tests replace `get_session_factory`?
2. Which test would fail if someone changed the default of `cors_origins` to `["*"]`?

**Try it:** in `ActivityRecorder.record`, comment out the `add_task` call, run the tests, and see which tests notice. Then undo.

---

## Daily exercise

Log a line when the application starts, naming the app: `Starting Workbase API`. Use FastAPI's `lifespan` (an async context manager passed to `FastAPI(lifespan=...)`) and a logger from `logging.getLogger("workbase")`.

## Daily challenge

Record an activity entry with the action `comment.added` (and the task title as the detail) whenever a comment is created. Write a test for it.

## Done when

- Creating a task, and completing a task, each produce an activity entry
- `GET /workspaces/{id}/activity` returns them to members only
- The server logs every request, and `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 12`.
