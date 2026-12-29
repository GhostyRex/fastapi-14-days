# Day 11, Lecture 1: Pagination

*FastAPI in 14 Days · Day 11 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Return task lists in pages: an envelope with `items`, `total`, `limit` and `offset`.

## Key ideas

- `query.limit(n).offset(k)`: skip `k` rows, then keep `n`.
- Count the filtered query as a subquery, without its order: the total counts every match, not the page.
- `class Page(BaseModel, Generic[T])`: one envelope, checked for each item type: `Page[TaskRead]`.
- Cap the limit (`le=100`), so nobody can ask for a million rows.
- `PaginationDep` reads `limit` and `offset` once, for any list.

## Commands

```bash
mkdir -p practice/day-11/01-pagination
python practice/day-11/01-pagination/example_d11_l01_01.py
python practice/day-11/01-pagination/example_d11_l01_02.py
python practice/day-11/01-pagination/example_d11_l01_03.py
python practice/day-11/01-pagination/cap_bug.py
python practice/day-11/01-pagination/total_bug.py
python practice/day-11/01-pagination/exercise_1_paginate.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-11/01-pagination/acme.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-11/01-pagination/alpha.json > /dev/null
source scripts/dev-users.sh && for n in 1 2 3 4 5; do call $ANA POST /projects/1/tasks @practice/day-11/01-pagination/t$n.json > /dev/null; done
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=1&offset=2'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2&offset=1'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2&offset=4'
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=0' | tail -1
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=101' | tail -1
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?offset=-1' | tail -1
python -m pytest -q
```

## Examples

### `example_d11_l01_01.py`: limit and offset in SQL

```python
# path: fastapi-in-14-days/practice/day-11/01-pagination/example_d11_l01_01.py
from sqlalchemy import Column, Integer, MetaData
from sqlalchemy import String, Table, select

metadata = MetaData()
tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String),
    Column("status", String),
    Column("due_date", String),
)

# tasks.c.id: the table's id column.
query = select(tasks).order_by(tasks.c.id)

# .limit(n).offset(k): skip k rows, then keep n.
print(query.limit(2).offset(1))
```

Output:

```text
SELECT tasks.id, tasks.title, tasks.status, tasks.due_date 
FROM tasks ORDER BY tasks.id
 LIMIT :param_1 OFFSET :param_2
```

Order by id, limit, offset: the database does the skipping, and sends only the page. The order by matters: without it, which rows come first isn't defined.

### `example_d11_l01_02.py`: count the filtered query, as a subquery, without its order

```python
# path: fastapi-in-14-days/practice/day-11/01-pagination/example_d11_l01_02.py
from sqlalchemy import Column, Integer, MetaData
from sqlalchemy import String, Table, func, select

metadata = MetaData()
tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String),
    Column("status", String),
    Column("due_date", String),
)
todo = tasks.c.status == "todo"
query = select(tasks).where(todo)
query = query.order_by(tasks.c.id)

# order_by(None) drops the order.
# q.subquery(): q, used as a table in another query.
inner = query.order_by(None).subquery()
print(select(func.count()).select_from(inner))
```

Output:

```text
SELECT count(*) AS count_1 
FROM (SELECT tasks.id AS id, tasks.title AS title, tasks.status AS status, tasks.due_date AS due_date 
FROM tasks 
WHERE tasks.status = :status_1) AS anon_1
```

Select count from the whole filtered query, without order by. The filter is kept, so the total counts only matching tasks. Ordering doesn't change a count, so order by none drops the wasted work.

### `example_d11_l01_03.py`: Page[T]: one envelope, checked for each item type

```python
# path: fastapi-in-14-days/practice/day-11/01-pagination/example_d11_l01_03.py
from typing import Generic, TypeVar
from pydantic import BaseModel, ValidationError

# TypeVar("T"): a stand-in for any one type.
T = TypeVar("T")

# Generic[T] lets the class take a type, as in Page[int]:
class Page(BaseModel, Generic[T]):
    """One page of items, and the total."""
    items: list[T]
    total: int

page = Page[int](items=[1, 2], total=5)
print(page.model_dump())

try:
    Page[int](items=["x"], total=1)
except ValidationError as error:
    print(error.errors()[0]["type"])
```

Output:

```text
{'items': [1, 2], 'total': 5}
int_parsing
```

The page, then int parsing: Page of int checks every item is an int. Workbase uses Page of TaskRead.

## Workbase: what this lecture adds

### `acme.json`: a workspace

```json
{"name": "Acme"}
```

### `alpha.json`: a project

```json
{"name": "Alpha"}
```

### `t1.json`: task T1

```json
{"title": "T1"}
```

### `t2.json`: task T2

```json
{"title": "T2"}
```

### `t3.json`: task T3

```json
{"title": "T3"}
```

### `t4.json`: task T4

```json
{"title": "T4"}
```

### `t5.json`: task T5

```json
{"title": "T5"}
```

### `app/pagination.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/pagination.py
from dataclasses import dataclass
from typing import Annotated, Generic, TypeVar
from fastapi import Depends, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")

class Page(BaseModel, Generic[T]):
    """One page of items, and the total."""
    items: list[T]
    total: int
    limit: int
    offset: int
# @dataclass writes __init__ from the fields:
@dataclass
class Pagination:
    """Which slice of the results to give."""
    limit: int
    offset: int

def get_pagination(
    limit: Annotated[
        int, Query(ge=1, le=100)
    ] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Pagination:
    """The limit and offset from the query."""
    return Pagination(limit=limit, offset=offset)
PaginationDep = Annotated[
    Pagination, Depends(get_pagination)
]

def paginate(
    db: Session, query: Select, page: Pagination
) -> dict:
    """One page of the query's results."""
    total = db.scalar(
        select(func.count()).select_from(
            query.order_by(None).subquery()
        )
    )
    items = db.scalars(
        query.limit(page.limit).offset(
            page.offset
        )
    ).all()
    return {
        "items": items,
        "total": total,
        "limit": page.limit,
        "offset": page.offset,
    }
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
from app.dependencies import (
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
    TaskUpdate,
)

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
    db: DbSession,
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
    return task

@router.get(
    "/projects/{project_id}/tasks",
    response_model=Page[TaskRead],
)

def list_tasks(
    project: ProjectDep,
    db: DbSession,
    page: PaginationDep,
):
    """Give a project's tasks, in id order."""
    query = (
        select(Task)
        .where(Task.project_id == project.id)
        .order_by(Task.id)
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
    data: TaskUpdate, task: TaskDep, db: DbSession
):
    """Change only the fields that were sent."""
    _check_assignee(
        db,
        task.project.workspace_id,
        data.assignee_id,
    )
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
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

### `tests/test_tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tasks.py
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.task import Task

def _make_project(
    client, workspace_id, name="Alpha"
):
    """Create a project; give its id."""
    return client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": name},
    ).json()["id"]

def _make_task(
    client, workspace_id, title="Write spec"
):

    """Create a task; give its id."""
    project_id = _make_project(
        client, workspace_id
    )
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": title},
    ).json()["id"]

def test_created_task_appears_nested_in_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    response = auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert response.status_code == 201
    project = auth_client.get(
        f"/projects/{project_id}"
    ).json()
    assert [
        task["title"] for task in project["tasks"]
    ] == ["Write spec"]

def test_task_for_missing_project_returns_404(
    auth_client,
):
    response = auth_client.post(
        "/projects/999/tasks",
        json={"title": "Orphan"},
    )
    assert response.status_code == 404

def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))

    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_project_deletes_its_tasks(
    auth_client, db, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert (
        auth_client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Task)).all() == []

def test_list_tasks_for_a_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Two"},
    )
    response = auth_client.get(
        f"/projects/{project_id}/tasks"
    )
    assert [
        task["title"]
        for task in response.json()["items"]
    ] == ["One", "Two"]

def test_update_changes_only_the_sent_fields(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert response.status_code == 200
    assert (
        response.json()["status"] == "in_progress"
    )
    assert (
        response.json()["title"] == "Write spec"
    )

def test_invalid_status_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "finished"},
    )
    assert response.status_code == 422

def test_null_title_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}", json={"title": None}
    )
    assert response.status_code == 422

def test_unknown_assignee_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": 999},
    )
    assert response.status_code == 422
    assert (
        response.json()["error"]["message"]
        == "Assignee must be a member of the"
        " workspace"
    )

def test_a_member_can_be_assigned(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": bob_id},
    )
    assert response.status_code == 200
    assert (
        response.json()["assignee_id"] == bob_id
    )

def test_missing_task_returns_404(auth_client):
    assert (
        auth_client.get("/tasks/999").status_code
        == 404
    )

def test_delete_task(auth_client, workspace_id):
    task_id = _make_task(
        auth_client, workspace_id
    )
    assert (
        auth_client.delete(
            f"/tasks/{task_id}"
        ).status_code
        == 204
    )
    assert (
        auth_client.get(
            f"/tasks/{task_id}"
        ).status_code
        == 404
    )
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
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-11/01-pagination/acme.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-11/01-pagination/alpha.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && for n in 1 2 3 4 5; do call $ANA POST /projects/1/tasks @practice/day-11/01-pagination/t$n.json > /dev/null; done
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=1&offset=2'
```

Expected:

```text
{"items":[{"id":3,"project_id":1,"title":"T3","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}],"total":5,"limit":1,"offset":2}
200
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks'
```

Expected:

```text
total=5 titles=T1,T2,T3,T4,T5
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2'
```

Expected:

```text
total=5 titles=T1,T2
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2&offset=1'
```

Expected:

```text
total=5 titles=T2,T3
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?limit=2&offset=4'
```

Expected:

```text
total=5 titles=T5
```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=0' | tail -1
```

Expected:

```text
422
```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?limit=101' | tail -1
```

Expected:

```text
422
```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?offset=-1' | tail -1
```

Expected:

```text
422
```

```bash
python -m pytest -q
```

Expected:

```text
.........................................................                [100%]
57 passed in 3.93s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Cap the limit, so nobody can ask for a million rows | `False` | `int, Query(ge=1)` | `# path: fastapi-in-14-days/practice/day-11/01-pagination/cap_bug.py`<br>`int, Query(ge=1, le=100)` |
| The total counts every matching item, not the page | `2` | `return {"items": page, "total": len(page)}` | `# path: fastapi-in-14-days/practice/day-11/01-pagination/total_bug.py`<br>`return {"items": page, "total": len(items)}` |

## Exercise

**The envelope** (`exercise_1_paginate.py`)

- Given: tasks T1 to T5
- Task: write paginate(items, limit, offset), returning the envelope, and print it for limit 2 and offset 4
- Expected: `{'items': ['T5'], 'total': 5, 'limit': 2, 'offset': 4}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-11/01-pagination/exercise_1_paginate.py
tasks = ["T1", "T2", "T3", "T4", "T5"]

def paginate(items, limit: int, offset: int):
    """One page of items, and the total."""
    return {
        "items": items[offset:offset + limit],
        "total": len(items),
        "limit": limit,
        "offset": offset,
    }

print(paginate(tasks, 2, 4))
```

</details>

## Recap

1. **Why return the total as well as the items?**
   So a client knows how many pages there are.
2. **Why do we cap limit at a hundred?**
   So one request can't make the server read and send a huge table.
3. **What does the page limit two, offset four contain when there are five tasks?**
   Just the fifth task.

## Try it

Ask for limit two, offset one hundred. The page is empty, but the total is still five. Is that an error?

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
