# Day 11: Filtering, sorting and pagination

**Today's working output:** task lists you can filter, search, sort and page through, so the API keeps working when a project has thousands of tasks.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

Today ends with requests like this one:

```
GET /projects/1/tasks?status=todo&q=login&sort=due_date&limit=10&offset=0
```

---

## Lecture 1: Pagination (about 15 min)

Returning every task in one response works for ten tasks and falls over at ten thousand. **Pagination** returns a page at a time. Two query parameters control it:

- `limit`: how many items per page (we cap it at 100, so nobody can ask for a million)
- `offset`: how many items to skip

A client also needs to know how many items exist in total, to draw page numbers. So a list endpoint now returns an **envelope**:

```json
{"items": [...], "total": 5, "limit": 2, "offset": 1}
```

The paging code is reusable, so it goes in its own module, together with a dependency that reads `limit` and `offset`. Create `app/pagination.py`:

<!-- file: app/pagination.py -->
```python
from dataclasses import dataclass
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


@dataclass
class Pagination:
    limit: int
    offset: int


def get_pagination(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Pagination:
    return Pagination(limit=limit, offset=offset)


PaginationDep = Annotated[Pagination, Depends(get_pagination)]


def paginate(db: Session, query: Select, page: Pagination) -> dict:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    items = db.scalars(query.limit(page.limit).offset(page.offset)).all()
    return {"items": items, "total": total, "limit": page.limit, "offset": page.offset}
```

Replace `app/routers/tasks.py`. Only `list_tasks` changes. It now returns a `Page` of tasks:

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import DbSession, ProjectDep, TaskDep
from app.models.membership import Membership
from app.models.task import Task
from app.pagination import Page, PaginationDep, paginate
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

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
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    _check_assignee(db, project.workspace_id, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=Page[TaskRead])
def list_tasks(project: ProjectDep, db: DbSession, page: PaginationDep):
    query = select(Task).where(Task.project_id == project.id).order_by(Task.id)
    return paginate(db, query, page)


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task: TaskDep):
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(data: TaskUpdate, task: TaskDep, db: DbSession):
    _check_assignee(db, task.project.workspace_id, data.assignee_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task: TaskDep, db: DbSession) -> None:
    db.delete(task)
    db.commit()
```

Replace `scripts/dev-users.sh`. It has two new helpers: `page_summary` prints a short summary of a page of tasks, and `seed_tasks` creates a workspace with four tasks for the next lectures:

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

The task list now returns an envelope instead of a plain list, so one old test needs a small fix:

```bash
sed -i 's/for task in response.json()\]/for task in response.json()["items"]]/' tests/test_tasks.py
```

**Validate** (empty database, server running)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
call $ANA POST /workspaces/1/projects '{"name": "Alpha"}' > /dev/null
for n in T1 T2 T3 T4 T5; do call $ANA POST /projects/1/tasks "{\"title\": \"$n\"}" > /dev/null; done
call $ANA GET '/projects/1/tasks?limit=1&offset=2'
page_summary $ANA '/projects/1/tasks'
page_summary $ANA '/projects/1/tasks?limit=2'
page_summary $ANA '/projects/1/tasks?limit=2&offset=1'
page_summary $ANA '/projects/1/tasks?limit=2&offset=4'
call $ANA GET '/projects/1/tasks?limit=0' | tail -1
call $ANA GET '/projects/1/tasks?limit=101' | tail -1
call $ANA GET '/projects/1/tasks?offset=-1' | tail -1
python -m pytest -q
```
Expected, in order:
- `{"items":[{"id":3,"project_id":1,"title":"T3","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}],"total":5,"limit":1,"offset":2}` then `200`
- `total=5 titles=T1,T2,T3,T4,T5`
- `total=5 titles=T1,T2`
- `total=5 titles=T2,T3`
- `total=5 titles=T5`
- `422`, `422` and `422`
- a final test line starting with `57 passed`

**Recap**
1. Why return `total` as well as the items?
2. Why do we cap `limit` at 100?
3. What does the page `?limit=2&offset=4` contain when there are five tasks?

**Try it:** request `?limit=2&offset=100`. The page is empty, but `total` is still 5. Is that an error?

---

## Lecture 2: Filtering and searching (about 15 min)

Filters narrow a list: by status, by priority, by assignee, or by a word in the title. Each filter is an optional query parameter. Together they are a **reusable dependency**: the next list that needs filters can use them too.

Enums in the signature (`TaskStatus`) mean FastAPI rejects an invalid value for you, with a 422.

Create `app/task_filters.py`:

<!-- file: app/task_filters.py -->
```python
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy import Select

from app.models.task import Task
from app.schemas.task import TaskPriority, TaskStatus


@dataclass
class TaskFilters:
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    q: str | None = None

    def apply(self, query: Select) -> Select:
        if self.status is not None:
            query = query.where(Task.status == self.status)
        if self.priority is not None:
            query = query.where(Task.priority == self.priority)
        if self.assignee_id is not None:
            query = query.where(Task.assignee_id == self.assignee_id)
        if self.q is not None:
            query = query.where(Task.title.icontains(self.q, autoescape=True))
        return query.order_by(Task.id)


def get_task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
) -> TaskFilters:
    return TaskFilters(status=status, priority=priority, assignee_id=assignee_id, q=q)


TaskFiltersDep = Annotated[TaskFilters, Depends(get_task_filters)]
```

`icontains(..., autoescape=True)` matches anywhere in the title, ignoring case, and treats a `%` typed by the user as a plain character.

In `app/routers/tasks.py`, make two changes. Import the dependency, and use it in `list_tasks`. Replace the file:

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import DbSession, ProjectDep, TaskDep
from app.models.membership import Membership
from app.models.task import Task
from app.pagination import Page, PaginationDep, paginate
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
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
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    _check_assignee(db, project.workspace_id, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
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
def update_task(data: TaskUpdate, task: TaskDep, db: DbSession):
    _check_assignee(db, task.project.workspace_id, data.assignee_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task: TaskDep, db: DbSession) -> None:
    db.delete(task)
    db.commit()
```

**Validate** (empty database; `seed_tasks` creates four tasks)
```bash
source scripts/dev-users.sh
seed_tasks
page_summary $ANA '/projects/1/tasks?status=todo'
page_summary $ANA '/projects/1/tasks?priority=high'
page_summary $ANA '/projects/1/tasks?status=todo&priority=high'
page_summary $ANA '/projects/1/tasks?q=login'
page_summary $ANA '/projects/1/tasks?q=LOGIN&status=todo'
page_summary $ANA '/projects/1/tasks?assignee_id=2'
call $ANA GET '/projects/1/tasks?status=finished' | tail -1
```
Expected, in order:
- `total=3 titles=Write spec,Fix login bug,Review login page`
- `total=2 titles=Write spec,Deploy`
- `total=1 titles=Write spec`
- `total=2 titles=Fix login bug,Review login page`
- `total=2 titles=Fix login bug,Review login page`
- `total=1 titles=Deploy`
- `422`

**Recap**
1. How do the filters combine when you send several of them: AND, or OR?
2. Why does `total` count only the filtered tasks?
3. Who rejected `status=finished`, and where is the list of allowed values?

**Try it:** search for `q=` with a `%` in it, like `q=%25`. What do you get?

---

## Lecture 3: Sorting (about 12 min)

`sort` picks the order. A minus sign means descending, as many APIs do: `sort=due_date` is soonest first, `sort=-due_date` is latest first. Allowed values are an enum, so a typo is a 422, never a guess.

Two details matter for correct paging:

- **Tasks without a due date go last**, in both directions.
- **Every sort ends with the task id.** If two tasks tie, the database could return them in any order, and a task could appear on two pages, or on none. A tie-breaker makes the order total.

Replace `app/task_filters.py`:

<!-- file: app/task_filters.py -->
```python
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy import Select

from app.models.task import Task
from app.schemas.task import TaskPriority, TaskStatus


class TaskSort(StrEnum):
    created_at = "created_at"
    created_at_desc = "-created_at"
    due_date = "due_date"
    due_date_desc = "-due_date"


SORT_ORDER = {
    TaskSort.created_at: (Task.created_at.asc(), Task.id.asc()),
    TaskSort.created_at_desc: (Task.created_at.desc(), Task.id.desc()),
    TaskSort.due_date: (Task.due_date.asc().nulls_last(), Task.id.asc()),
    TaskSort.due_date_desc: (Task.due_date.desc().nulls_last(), Task.id.desc()),
}


@dataclass
class TaskFilters:
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    q: str | None = None
    sort: TaskSort = TaskSort.created_at

    def apply(self, query: Select) -> Select:
        if self.status is not None:
            query = query.where(Task.status == self.status)
        if self.priority is not None:
            query = query.where(Task.priority == self.priority)
        if self.assignee_id is not None:
            query = query.where(Task.assignee_id == self.assignee_id)
        if self.q is not None:
            query = query.where(Task.title.icontains(self.q, autoescape=True))
        return query.order_by(*SORT_ORDER[self.sort])


def get_task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    sort: TaskSort = TaskSort.created_at,
) -> TaskFilters:
    return TaskFilters(
        status=status, priority=priority, assignee_id=assignee_id, q=q, sort=sort
    )


TaskFiltersDep = Annotated[TaskFilters, Depends(get_task_filters)]
```

**Validate** (empty database)
```bash
source scripts/dev-users.sh
seed_tasks
page_summary $ANA '/projects/1/tasks?sort=due_date'
page_summary $ANA '/projects/1/tasks?sort=-due_date'
page_summary $ANA '/projects/1/tasks?sort=-created_at'
page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=0'
page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=2'
call $ANA GET '/projects/1/tasks?sort=title' | tail -1
```
Expected, in order:
- `total=4 titles=Fix login bug,Review login page,Write spec,Deploy`
- `total=4 titles=Write spec,Review login page,Fix login bug,Deploy`
- `total=4 titles=Review login page,Deploy,Fix login bug,Write spec`
- `total=3 titles=Fix login bug,Review login page`
- `total=3 titles=Write spec`
- `422`

The last two lines are one filtered, sorted list read in two pages, with no task missing or repeated.

**Recap**
1. Why do tasks without a due date go last in both directions?
2. What goes wrong with paging if two tasks tie in the sort and there is no tie-breaker?
3. Why is `sort` an enum and not a free string?

**Try it:** `?sort=due_date&limit=1`, then `&offset=1`, `&offset=2` and `&offset=3`. You walk the whole list in order.

---

## Lecture 4: Tests for lists (about 15 min)

List endpoints break in quiet ways: a filter that ignores one condition, a page that repeats an item. Tests with a known dataset catch both.

Create `tests/test_task_queries.py`:

<!-- file: tests/test_task_queries.py -->
```python
import pytest

TASKS = [
    {"title": "Write spec", "priority": "high", "due_date": "2030-03-01"},
    {"title": "Fix login bug", "due_date": "2030-01-01"},
    {"title": "Deploy", "status": "done", "priority": "high"},
    {"title": "Review login page", "priority": "low", "due_date": "2030-02-01"},
]


@pytest.fixture
def project_id(auth_client, workspace_id):
    project = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    project_id = project.json()["id"]
    for task in TASKS:
        auth_client.post(f"/projects/{project_id}/tasks", json=task)
    return project_id


def _titles(response):
    return [task["title"] for task in response.json()["items"]]


def test_pages_report_the_total(auth_client, project_id):
    page = auth_client.get(f"/projects/{project_id}/tasks?limit=2").json()
    assert len(page["items"]) == 2
    assert (page["total"], page["limit"], page["offset"]) == (4, 2, 0)


def test_offset_skips_items(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?limit=2&offset=2")
    assert _titles(response) == ["Deploy", "Review login page"]


def test_limit_and_offset_are_bounded(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    assert auth_client.get(f"{url}?limit=0").status_code == 422
    assert auth_client.get(f"{url}?limit=101").status_code == 422
    assert auth_client.get(f"{url}?offset=-1").status_code == 422


def test_filter_by_status(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?status=todo")
    assert response.json()["total"] == 3


def test_filter_by_priority(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?priority=high")
    assert _titles(response) == ["Write spec", "Deploy"]


def test_filters_combine(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?status=todo&priority=high")
    assert _titles(response) == ["Write spec"]


def test_search_ignores_case(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?q=LOGIN")
    assert _titles(response) == ["Fix login bug", "Review login page"]


def test_filter_by_assignee(auth_client, make_client, workspace_id, project_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    auth_client.patch("/tasks/3", json={"assignee_id": bob_id})
    response = auth_client.get(f"/projects/{project_id}/tasks?assignee_id={bob_id}")
    assert _titles(response) == ["Deploy"]


def test_sort_by_due_date_puts_missing_dates_last(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?sort=due_date")
    assert _titles(response) == ["Fix login bug", "Review login page", "Write spec", "Deploy"]


def test_sort_descending(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?sort=-due_date")
    assert _titles(response) == ["Write spec", "Review login page", "Fix login bug", "Deploy"]


def test_unknown_sort_and_status_are_rejected(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    assert auth_client.get(f"{url}?sort=title").status_code == 422
    assert auth_client.get(f"{url}?status=finished").status_code == 422
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `68 passed`.

**Recap**
1. Why does `test_offset_skips_items` expect exactly those two titles?
2. Which test would fail if the sort had no tie-breaker and two tasks shared a due date?

**Try it:** in `TaskFilters.apply`, delete the `priority` filter lines, run the tests, and see which tests notice. Then undo.

---

## Daily exercise

Give the projects list the same treatment: `GET /workspaces/{id}/projects` should return a `Page[ProjectRead]` and use `PaginationDep`, instead of its own `limit` parameter. Update the one test that reads the old list shape.

## Daily challenge

Add `GET /tasks/mine`: the tasks assigned to the current user across all workspaces they belong to. It should reuse the filters and pagination. Careful: `/tasks/mine` must be declared **before** `/tasks/{task_id}`, or FastAPI will try to read `mine` as a task id.

## Done when

- `GET /projects/{id}/tasks?status=todo&sort=due_date&limit=10&offset=0` works
- Tests cover at least two filters, sorting and pagination, and `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 11`.
