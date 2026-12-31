# Day 12, Lecture 2: Recording activity in the background

*FastAPI in 14 Days · Day 12 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Record task events in a workspace's activity feed, in the background, through a factory tests can swap.

## Key ideas

- `get_session_factory` hides the factory behind a dependency, so tests can swap it.
- `ActivityRecorder` (`RecorderDep`) queues writes with `BackgroundTasks`.
- Decide "just completed" before changing the task: remember the old status first.
- A feed is newest first: order by `created_at` descending.
- A failed activity write is logged, never shown to the client.

## Commands

```bash
mkdir -p practice/day-12/02-recording-activity
python practice/day-12/02-recording-activity/example_d12_l02_01.py
python practice/day-12/02-recording-activity/completed_bug.py
python practice/day-12/02-recording-activity/order_bug.py
python practice/day-12/02-recording-activity/exercise_1_recorder.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-12/02-recording-activity/acme.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-12/02-recording-activity/alpha.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-12/02-recording-activity/write-spec.json > /dev/null
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-12/02-recording-activity/in-progress.json > /dev/null
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-12/02-recording-activity/done.json > /dev/null
sleep 1
source scripts/dev-users.sh && activity_summary $ANA /workspaces/1/activity
source scripts/dev-users.sh && call $CAROL GET /workspaces/1/activity | tail -1
```

## Examples

### `example_d12_l02_01.py`: a factory behind a dependency: tests can swap it

```python
# path: fastapi-in-14-days/practice/day-12/02-recording-activity/example_d12_l02_01.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

REAL = "real database"

def get_session_factory():
    """The factory that opens sessions."""
    return lambda: REAL
app = FastAPI()
Factory = Annotated[
    object, Depends(get_session_factory)
]

@app.get("/where")
def where(factory: Factory) -> dict:
    """Say which database the session is on."""
    return {"session": factory()}

client = TestClient(app)
print(client.get("/where").json())

def test_factory():
    """A factory for the test database."""
    return lambda: "test database"

overrides = app.dependency_overrides
overrides[get_session_factory] = test_factory
print(client.get("/where").json())
```

Output:

```text
{'session': 'real database'}
{'session': 'test database'}
```

The real database, then the test database. The route didn't change. That's how Workbase's tests will keep background writes out of workbase dot D B.

## Workbase: what this lecture adds

### `acme.json`: a request body

```json
{"name": "Acme"}
```

### `alpha.json`: a request body

```json
{"name": "Alpha"}
```

### `write-spec.json`: a request body

```json
{"title": "Write spec"}
```

### `in-progress.json`: a request body

```json
{"status": "in_progress"}
```

### `done.json`: a request body

```json
{"status": "done"}
```

### `app/activity.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/activity.py
import logging
from typing import Annotated
from fastapi import BackgroundTasks, Depends
from app.core.database import SessionLocal
from app.models.activity_log import ActivityLog

logger = logging.getLogger("workbase.activity")

def get_session_factory():
    """The session factory to record with."""
    return SessionLocal

def write_activity(
    session_factory,
    workspace_id: int,
    user_id: int,
    action: str,
    detail: str | None,
) -> None:
    """Save one entry; never fail the request."""
    # This runs after the response, in its own session:
    try:
        with session_factory() as db:
            db.add(
                ActivityLog(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    action=action,
                    detail=detail,
                )
            )
            db.commit()
    except Exception:
        logger.exception(
            "Could not record activity %s", action
        )

class ActivityRecorder:
    """Queues activity entries to save later."""

    def __init__(
        self,
        background: BackgroundTasks,
        session_factory,
    ) -> None:
        """Keep what record needs."""
        self.background = background
        self.session_factory = session_factory

    def record(
        self,
        workspace_id: int,
        user_id: int,
        action: str,
        detail: str | None = None,
    ) -> None:
        """Save an entry after the response."""
        self.background.add_task(
            write_activity,
            self.session_factory,
            workspace_id,
            user_id,
            action,
            detail,
        )

def get_recorder(
    background: BackgroundTasks,
    session_factory=Depends(get_session_factory),
) -> ActivityRecorder:
    """A recorder for this request."""
    return ActivityRecorder(
        background, session_factory
    )
RecorderDep = Annotated[
    ActivityRecorder, Depends(get_recorder)
]
```

### `app/schemas/activity.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/activity.py
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class ActivityRead(BaseModel):
    """What a client sees of an entry."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    user_id: int
    action: str
    detail: str | None = None
    created_at: datetime
```

### `app/routers/activity.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/activity.py
from fastapi import APIRouter
from sqlalchemy import select
from app.dependencies import DbSession, MemberDep
from app.models.activity_log import ActivityLog
from app.pagination import (
    Page,
    PaginationDep,
    paginate,
)
from app.schemas.activity import ActivityRead

router = APIRouter(tags=["activity"])

@router.get(
    "/workspaces/{workspace_id}/activity",
    response_model=Page[ActivityRead],
)

def list_activity(
    membership: MemberDep,
    db: DbSession,
    page: PaginationDep,
):
    """Give a workspace's recent activity."""
    query = select(ActivityLog).where(
        ActivityLog.workspace_id
        == membership.workspace_id
    )
    return paginate(
        db,
        query.order_by(ActivityLog.id.desc()),
        page,
    )
```

### `app/routers/tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/tasks.py
from fastapi import (
    APIRouter,
    HTTPException,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.activity import RecorderDep
from app.dependencies import (
    CurrentUser,
    DbSession,
    ProjectDep,
    TaskDep,
)
from app.models.membership import Membership
from app.models.task import Task
from app.pagination import (
    Page,
    PaginationDep,
    paginate,
)
from app.schemas.task import (
    TaskCreate,
    TaskRead,
    TaskStatus,
    TaskUpdate,
)
from app.task_filters import TaskFiltersDep

router = APIRouter(tags=["tasks"])


def _check_assignee(
    db: Session,
    workspace_id: int,
    assignee_id: int | None,
) -> None:
    """Reject an assignee who isn't a member."""
    if assignee_id is None:
        return
    is_member = db.scalars(
        select(Membership).where(
            Membership.workspace_id
            == workspace_id,
            Membership.user_id == assignee_id,
        )
    ).first()

    if is_member is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Assignee must be a member of the"
                " workspace"
            ),
        )

@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)

def create_task(
    data: TaskCreate,
    project: ProjectDep,
    user: CurrentUser,
    db: DbSession,
    recorder: RecorderDep,
):
    """Add a task to a project."""
    _check_assignee(
        db, project.workspace_id, data.assignee_id
    )
    task = Task(
        project_id=project.id, **data.model_dump()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    recorder.record(
        project.workspace_id,
        user.id,
        "task.created",
        task.title,
    )
    return task

@router.get(
    "/projects/{project_id}/tasks",
    response_model=Page[TaskRead],
)

def list_tasks(
    project: ProjectDep,
    db: DbSession,
    filters: TaskFiltersDep,
    page: PaginationDep,
):
    """Filter, sort and page a project's tasks."""
    query = filters.apply(
        select(Task).where(
            Task.project_id == project.id
        )
    )
    return paginate(db, query, page)

@router.get(
    "/tasks/{task_id}", response_model=TaskRead
)

def get_task(task: TaskDep):
    """Give one task, or a 404."""
    return task

@router.patch(
    "/tasks/{task_id}", response_model=TaskRead
)

def update_task(
    data: TaskUpdate,
    task: TaskDep,
    user: CurrentUser,
    db: DbSession,
    recorder: RecorderDep,
):
    """Change only the fields that were sent."""
    workspace_id = task.project.workspace_id
    _check_assignee(
        db, workspace_id, data.assignee_id
    )
    just_completed = (
        data.status == TaskStatus.done
        and task.status != TaskStatus.done
    )
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)

    if just_completed:
        recorder.record(
            workspace_id,
            user.id,
            "task.completed",
            task.title,
        )
    return task

@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_task(
    task: TaskDep, db: DbSession
) -> None:
    """Delete a task."""
    db.delete(task)
    db.commit()
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.core.errors import (
    register_error_handlers,
)
from app.dependencies import get_current_user
from app.routers import (
    activity,
    auth,
    comments,
    projects,
    tasks,
    users,
    workspaces,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
register_error_handlers(app)
protected = [Depends(get_current_user)]
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(
    workspaces.router, dependencies=protected
)
app.include_router(
    projects.router, dependencies=protected
)
app.include_router(
    tasks.router, dependencies=protected
)
app.include_router(
    comments.router, dependencies=protected
)
app.include_router(
    activity.router, dependencies=protected
)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

### `scripts/dev-users.sh`: as it stands at the end of this lecture

```bash
# path: fastapi-in-14-days/scripts/dev-users.sh
# Usage: source scripts/dev-users.sh
# Registers ana, bob and carol (if they do not exist yet), logs them in, and sets $ANA, $BOB and $CAROL.
# On an empty database they get ids 1, 2 and 3.
# ${VAR:-x} is VAR, or x when VAR is unset.
BASE=${BASE:-http://127.0.0.1:8000}
JSON="Content-Type: application/json"
PASSWORD="s3cret-pass"

for who in ana bob carol; do
  user="{\"email\": \"$who@example.com\","
  user="$user \"full_name\": \"$who\","
  user="$user \"password\": \"$PASSWORD\"}"
  url="$BASE/auth/register"
  curl -so /dev/null -H "$JSON" -d "$user" "$url"
done
# login <name> prints that user's access token:
login() {
  local form="username=$1@example.com"
  form="$form&password=$PASSWORD"
  curl -s -d "$form" "$BASE/auth/login" |
    python -c '
import sys, json
print(json.load(sys.stdin)["access_token"])'
}
# $(cmd) is what cmd prints.
ANA=$(login ana)
BOB=$(login bob)
CAROL=$(login carol)
# Usage: call <token> <METHOD> <path> [json-body]
# Prints the response body, then the HTTP status code on its own line:
call() {
  # local: a variable only this function sees.
  local token=$1 method=$2 path=$3 body=${4:-}
  # args=(...) is a list; "${args[@]}" spreads it.
  local args=(-s -w "\n%{http_code}\n")
  args+=(-X "$method")
  args+=(-H "Authorization: Bearer $token")

  if [ -n "$body" ]; then
    args+=(-H "$JSON" -d "$body")
  fi
  curl "${args[@]}" "$BASE$path"
}
# Usage: page_summary <token> <path>
# Prints "total=<n> titles=<title,title,...>" for a page of tasks:
page_summary() {
  local auth="Authorization: Bearer $1"
  curl -s -H "$auth" "$BASE$2" |
    python -c '
import sys, json
page = json.load(sys.stdin)
titles = [t["title"] for t in page["items"]]
joined = ",".join(titles)
total = page["total"]
print(f"total={total} titles={joined}")'
}
# Usage: activity_summary <token> <path>
# Prints "total=<n> actions=<action:detail,...>" for a page of activity:
activity_summary() {
  local auth="Authorization: Bearer $1"
  curl -s -H "$auth" "$BASE$2" |
    python -c '
import sys, json
page = json.load(sys.stdin)
pairs = []

for a in page["items"]:
    action, detail = a["action"], a["detail"]
    pairs.append(f"{action}:{detail}")
joined = ",".join(pairs)
total = page["total"]
print(f"total={total} actions={joined}")'
}
# Usage: seed_tasks   (on an empty database)
# Creates workspace 1 (Ana owner, Bob member), project 1 and four tasks. Task 3 is assigned to Bob.
# f() { ...; } > /dev/null hides all f's output:
seed_tasks() {
  local ws=/workspaces/1 t=/projects/1/tasks
  local bob='{"email": "bob@example.com"}'
  call $ANA POST /workspaces '{"name": "Acme"}'
  call $ANA POST $ws/members "$bob"
  call $ANA POST $ws/projects '{"name": "Alpha"}'
  call $ANA POST $t '{
    "title": "Write spec",
    "priority": "high",
    "due_date": "2030-03-01"}'
  call $ANA POST $t '{
    "title": "Fix login bug",
    "due_date": "2030-01-01"}'
  call $ANA POST $t '{
    "title": "Deploy",
    "status": "done", "priority": "high"}'
  call $ANA POST $t '{
    "title": "Review login page",
    "priority": "low",
    "due_date": "2030-02-01"}'
  call $ANA PATCH /tasks/3 '{"assignee_id": 2}'
} > /dev/null
```

## Validate

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-12/02-recording-activity/acme.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-12/02-recording-activity/alpha.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-12/02-recording-activity/write-spec.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-12/02-recording-activity/in-progress.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-12/02-recording-activity/done.json > /dev/null
```

Expected:

```text

```

```bash
sleep 1
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && activity_summary $ANA /workspaces/1/activity
```

Expected:

```text
total=2 actions=task.completed:Write spec,task.created:Write spec
```

```bash
source scripts/dev-users.sh && call $CAROL GET /workspaces/1/activity | tail -1
```

Expected:

```text
404
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Decide 'just completed' before changing the task | `[]` | `just_done = done and task.status != "done"` | `# path: fastapi-in-14-days/practice/day-12/02-recording-activity/completed_bug.py`<br>`was_done = task.status == "done"`<br>`just_done = done and not was_done` |
| A feed is newest first: descending | `task.created` |  | `# path: fastapi-in-14-days/practice/day-12/02-recording-activity/order_bug.py`<br>`reverse=True,` |

## Exercise

**Record a ping** (`exercise_1_recorder.py`)

- Given: a log list
- Task: write a Recorder holding the background tasks, a get_recorder dependency, and GET /ping that records ping; print the log after one request
- Expected: `['ping']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-12/02-recording-activity/exercise_1_recorder.py
from typing import Annotated
from fastapi import BackgroundTasks, Depends
from fastapi import FastAPI
from fastapi.testclient import TestClient

log = []

class Recorder:
    """Queues log entries to save later."""

    def __init__(
        self, background: BackgroundTasks
    ) -> None:
        """Keep the background tasks."""
        self.background = background

    def record(self, action: str) -> None:
        """Log the action after the response."""
        tasks = self.background
        tasks.add_task(log.append, action)

def get_recorder(background: BackgroundTasks):
    """A recorder for this request."""
    return Recorder(background)

app = FastAPI()
Record = Annotated[
    Recorder, Depends(get_recorder)
]

@app.get("/ping")
def ping(recorder: Record) -> dict:
    """Record a ping."""
    recorder.record("ping")
    return {}

TestClient(app).get("/ping")
print(log)  # ['ping']
```

</details>

## Recap

1. **Why does write activity open its own session instead of using the request's?**
   It runs after the response, outside the request's work. Its own session doesn't depend on the request, and tests can swap the factory.
2. **Why is the body of write activity wrapped in try and except?**
   A failed activity entry must never crash anything. It's logged instead.
3. **Why do we only record when a task becomes done, not on every update?**
   The feed should show what matters, not every small change.

## Try it

Complete the same task twice. How many task completed entries do you get?

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
