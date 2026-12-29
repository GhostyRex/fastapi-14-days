# Day 11, Lecture 2: Filtering and searching

*FastAPI in 14 Days · Day 11 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Filter tasks by status, priority and assignee, and search their titles.

## Key ideas

- `where` after `where`: the conditions combine with AND.
- `where` returns a new query: keep it, `query = query.where(...)`.
- A `TaskFilters` dependency collects the optional query parameters in one object.
- `Task.title.icontains(q, autoescape=True)`: a `%` in the search is a `%`, not a wildcard.
- `seed_tasks` in `scripts/dev-users.sh` creates four known tasks for trying filters.

## Commands

```bash
mkdir -p practice/day-11/02-filtering-and-searching
python practice/day-11/02-filtering-and-searching/example_d11_l02_01.py
python practice/day-11/02-filtering-and-searching/example_d11_l02_02.py
python practice/day-11/02-filtering-and-searching/reassign_bug.py
python practice/day-11/02-filtering-and-searching/escape_bug.py
python practice/day-11/02-filtering-and-searching/exercise_1_filters.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && seed_tasks
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?priority=high'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&priority=high'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?q=login'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?q=LOGIN&status=todo'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?assignee_id=2'
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?status=finished' | tail -1
```

## Examples

### `example_d11_l02_01.py`: where after where: the conditions combine with AND

```python
# path: fastapi-in-14-days/practice/day-11/02-filtering-and-searching/example_d11_l02_01.py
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
todo = tasks.c.status == "todo"
query = select(tasks).where(todo)
query = query.where(tasks.c.title == "Deploy")
print(query)
```

Output:

```text
SELECT tasks.id, tasks.title, tasks.status, tasks.due_date 
FROM tasks 
WHERE tasks.status = :status_1 AND tasks.title = :title_1
```

Status equals, and title equals. Each where returns a new query with one more condition, so we can add filters one by one, only for those that were sent.

### `example_d11_l02_02.py`: a filters dependency: optional query parameters in one object

```python
# path: fastapi-in-14-days/practice/day-11/02-filtering-and-searching/example_d11_l02_02.py
from dataclasses import asdict, dataclass
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

@dataclass
class Filters:
    """Which tasks to list."""
    status: str | None = None
    q: str | None = None

def get_filters(
    status: str | None = None,
    q: str | None = None,
) -> Filters:
    """The filters from the query string."""
    return Filters(status=status, q=q)

app = FastAPI()
Wanted = Annotated[Filters, Depends(get_filters)]

@app.get("/tasks")
def list_tasks(filters: Wanted) -> dict:
    """Give back the filters."""
    # asdict(obj) turns a data class into a dict.
    return asdict(filters)

client = TestClient(app)
found = client.get("/tasks?status=todo&q=login")
print(found.json())
print(client.get("/tasks").json())
```

Output:

```text
{'status': 'todo', 'q': 'login'}
{'status': None, 'q': None}
```

Both filters, then both None. The route gets one object, and the next list that needs these filters can ask for the same dependency.

## Workbase: what this lecture adds

### `app/task_filters.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/task_filters.py
from dataclasses import dataclass
from typing import Annotated
from fastapi import Depends, Query
from sqlalchemy import Select
from app.models.task import Task
from app.schemas.task import (
    TaskPriority,
    TaskStatus,
)

@dataclass
class TaskFilters:
    """Which tasks to list, and in what order."""
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    q: str | None = None

    def apply(self, query: Select) -> Select:
        """Narrow and order the query."""

        if self.status is not None:
            query = query.where(
                Task.status == self.status
            )

        if self.priority is not None:
            query = query.where(
                Task.priority == self.priority
            )

        if self.assignee_id is not None:
            query = query.where(
                Task.assignee_id
                == self.assignee_id
            )

        if self.q is not None:
            # icontains(s): holds s, in any case.
            query = query.where(
                Task.title.icontains(
                    self.q, autoescape=True
                )
            )
        return query.order_by(Task.id)

def get_task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    q: Annotated[
        str | None,
        Query(min_length=1, max_length=100),
    ] = None,
) -> TaskFilters:
    """The filters from the query string."""
    return TaskFilters(
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        q=q,
    )
TaskFiltersDep = Annotated[
    TaskFilters, Depends(get_task_filters)
]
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
    filters: TaskFiltersDep,
    page: PaginationDep,
):
    """Give a project's tasks, in id order."""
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

## Validate

```bash
source scripts/dev-users.sh && seed_tasks
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo'
```

Expected:

```text
total=3 titles=Write spec,Fix login bug,Review login page
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?priority=high'
```

Expected:

```text
total=2 titles=Write spec,Deploy
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&priority=high'
```

Expected:

```text
total=1 titles=Write spec
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?q=login'
```

Expected:

```text
total=2 titles=Fix login bug,Review login page
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?q=LOGIN&status=todo'
```

Expected:

```text
total=2 titles=Fix login bug,Review login page
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?assignee_id=2'
```

Expected:

```text
total=1 titles=Deploy
```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?status=finished' | tail -1
```

Expected:

```text
422
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Where returns a new query: keep it | `3` | `query.where(tasks.c.status == status)` | `# path: fastapi-in-14-days/practice/day-11/02-filtering-and-searching/reassign_bug.py`<br>`query = query.where(tasks.c.status == status)` |
| Autoescape=True: a % in the search is a %, not a wildcard | `2` | `"50%"` | `# path: fastapi-in-14-days/practice/day-11/02-filtering-and-searching/escape_bug.py`<br>`"50%", autoescape=True` |

## Exercise

**Status and priority** (`exercise_1_filters.py`)

- Given: three tasks: Write spec (todo, high), Fix login bug (todo, medium), Deploy (done, high)
- Task: write filter_tasks(status=None, priority=None), combining the filters that are set, and print the titles for status todo, priority high, and both
- Expected: `['Write spec', 'Fix login bug'] / ['Write spec', 'Deploy'] / ['Write spec']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-11/02-filtering-and-searching/exercise_1_filters.py
spec = {"id": 1, "title": "Write spec"}

# d |= other adds other's keys and values to d.
spec |= {"status": "todo", "priority": "high"}
spec["due"] = "2030-03-01"
fix = {"id": 2, "title": "Fix login bug"}
fix |= {"status": "todo", "priority": "medium"}
fix["due"] = "2030-01-01"
deploy = {"id": 3, "title": "Deploy"}
deploy |= {"status": "done", "priority": "high"}
deploy["due"] = None
tasks = [spec, fix, deploy]

def only(found, key, value):
    """The tasks whose key is value."""
    return [t for t in found if t[key] == value]

def filter_tasks(status=None, priority=None):
    """The titles of the tasks that match."""
    found = tasks

    if status is not None:
        found = only(found, "status", status)

    if priority is not None:
        found = only(found, "priority", priority)
    return [t["title"] for t in found]

print(filter_tasks(status="todo"))
print(filter_tasks(priority="high"))
print(filter_tasks("todo", "high"))
```

</details>

## Recap

1. **How do the filters combine when you send several: AND, or OR?**
   AND: each one narrows the list further.
2. **Why does the total count only the filtered tasks?**
   paginate counts the query after the filters are applied.
3. **Who rejected status finished, and where is the list of allowed values?**
   FastAPI, from the TaskStatus enum in the task schemas.

## Try it

Search for q equals percent two five, a percent sign in a URL. What do you get?

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
