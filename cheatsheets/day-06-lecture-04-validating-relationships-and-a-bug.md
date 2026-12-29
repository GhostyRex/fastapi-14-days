# Day 6, Lecture 4: Validating relationships, and a bug from Day 3

*FastAPI in 14 Days · Day 6 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Check that an assignee exists before saving, and fix a Day 3 bug with `model_fields_set`.

## Key ideas

- `data.model_fields_set` is the set of fields the client actually sent.
- Check for `None` with `is not None`, not with truthiness: `0` and `""` are falsy but real values.
- An assignee who doesn't exist is a 422 with a clear message, not a database error.
- Sending `"name": null` to a required field is refused.
- Validate relationships in the route, where you can name the problem for the client.

## Commands

```bash
mkdir -p practice/day-06/04-validating-relationships-and-a-bug
python practice/day-06/04-validating-relationships-and-a-bug/example_d06_l04_01.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-06/04-validating-relationships-and-a-bug/alpha.json http://127.0.0.1:8000/projects
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH --json @practice/day-06/04-validating-relationships-and-a-bug/null-name.json http://127.0.0.1:8000/projects/1
python practice/day-06/04-validating-relationships-and-a-bug/truthy_bug.py
python practice/day-06/04-validating-relationships-and-a-bug/exercise_1_check.py
curl -s -o /dev/null --json @practice/day-06/04-validating-relationships-and-a-bug/one.json http://127.0.0.1:8000/projects/1/tasks
curl -s -X PATCH --json @practice/day-06/04-validating-relationships-and-a-bug/assignee.json http://127.0.0.1:8000/tasks/1
```

## Examples

### `example_d06_l04_01.py`: model_fields_set: which fields the client actually sent

```python
# path: fastapi-in-14-days/practice/day-06/04-validating-relationships-and-a-bug/example_d06_l04_01.py
from pydantic import BaseModel

class Change(BaseModel):
    """A change to a task's assignee."""
    assignee_id: int | None = None

missing = Change()
null = Change(assignee_id=None)
seven = Change(assignee_id=7)

for change in [missing, null, seven]:
    # m.model_fields_set: the fields that were given.
    sent = change.model_fields_set
    print(sent, change.assignee_id)
```

Output:

```text
set() None
{'assignee_id'} None
{'assignee_id'} 7
```

An empty set and None; assignee id and None; assignee id and seven. The second and the first look the same if you only read the value. Null means unassign; missing means leave it alone.

## Workbase: what this lecture adds

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `null-name.json`: an update that erases the name

```json
{"name": null}
```

### `one.json`: a task called One

```json
{"title": "One"}
```

### `assignee.json`: an assignee who doesn't exist

```json
{"assignee_id": 999}
```

### `app/schemas/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/project.py
from enum import StrEnum
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.task import TaskRead

class ProjectStatus(StrEnum):
    """The statuses a project can have."""
    active = "active"
    archived = "archived"

class ProjectCreate(BaseModel):
    """What a client sends to create a project."""
    name: str = Field(
        min_length=3, max_length=100
    )
    description: str | None = Field(
        default=None, max_length=500
    )
    status: ProjectStatus = ProjectStatus.active

class ProjectUpdate(BaseModel):
    """What a client may change in a project."""
    # name is str, not str | None: null is rejected.
    name: str = Field(
        default=None, min_length=3, max_length=100
    )
    description: str | None = Field(
        default=None, max_length=500
    )
    status: ProjectStatus = None

class ProjectRead(BaseModel):
    """What a client sees of a project."""
    # from_attributes=True reads an object's attributes.
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    name: str
    description: str | None = None
    status: ProjectStatus

class ProjectDetail(ProjectRead):
    """A project, with its tasks."""
    tasks: list[TaskRead] = []
```

### `app/schemas/task.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/task.py
from datetime import date
from enum import StrEnum
from pydantic import BaseModel, ConfigDict, Field

class TaskStatus(StrEnum):
    """The statuses a task can have."""
    todo = "todo"
    in_progress = "in_progress"
    done = "done"

class TaskPriority(StrEnum):
    """The priorities a task can have."""
    low = "low"
    medium = "medium"
    high = "high"

class TaskCreate(BaseModel):
    """What a client sends to create a task."""
    title: str = Field(
        min_length=1, max_length=200
    )
    description: str | None = Field(
        default=None, max_length=2000
    )
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    assignee_id: int | None = None
    due_date: date | None = None

class TaskUpdate(BaseModel):
    """What a client may change in a task."""
    # title is str, not str | None: null is rejected.
    # A field that's left out is skipped (exclude_unset).
    title: str = Field(
        default=None, min_length=1, max_length=200
    )
    description: str | None = Field(
        default=None, max_length=2000
    )
    status: TaskStatus = None
    priority: TaskPriority = None
    assignee_id: int | None = None
    due_date: date | None = None

class TaskRead(BaseModel):
    """What a client sees of a task."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    project_id: int
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: int | None = None
    due_date: date | None = None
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
from app.dependencies import DbSession, ProjectDep
from app.models.task import Task
from app.models.user import User
from app.schemas.task import (
    TaskCreate,
    TaskRead,
    TaskUpdate,
)

router = APIRouter(tags=["tasks"])

def _find_task(db: Session, task_id: int) -> Task:
    """The task with this id, or a 404."""
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )
    return task

def _check_assignee(
    db: Session, assignee_id: int | None
) -> None:
    """Reject an assignee who isn't a user."""

    if (
        assignee_id is not None
        and db.get(User, assignee_id) is None
    ):
        raise HTTPException(
            status_code=422,
            detail="Assignee not found",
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
    _check_assignee(db, data.assignee_id)
    task = Task(
        project_id=project.id, **data.model_dump()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@router.get(
    "/projects/{project_id}/tasks",
    response_model=list[TaskRead],
)

def list_tasks(
    project: ProjectDep, db: DbSession
):
    """Give a project's tasks, in id order."""
    return db.scalars(
        select(Task)
        .where(Task.project_id == project.id)
        .order_by(Task.id)
    ).all()

@router.get(
    "/tasks/{task_id}", response_model=TaskRead
)

def get_task(task_id: int, db: DbSession):
    """Give one task, or a 404."""
    return _find_task(db, task_id)

@router.patch(
    "/tasks/{task_id}", response_model=TaskRead
)

def update_task(
    task_id: int, data: TaskUpdate, db: DbSession
):
    """Change only the fields that were sent."""
    task = _find_task(db, task_id)
    _check_assignee(db, data.assignee_id)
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
    task_id: int, db: DbSession
) -> None:
    """Delete a task."""
    db.delete(_find_task(db, task_id))
    db.commit()
```

## Validate

```bash
curl -s -X PATCH --json @practice/day-06/04-validating-relationships-and-a-bug/assignee.json http://127.0.0.1:8000/tasks/1
```

Expected:

```text
{"detail":"Assignee not found"}
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH --json @practice/day-06/04-validating-relationships-and-a-bug/null-name.json http://127.0.0.1:8000/projects/1
```

Expected:

```text
422
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Check for None with is not None, not with truthiness | `ok` | `if assignee_id and unknown:` | `# path: fastapi-in-14-days/practice/day-06/04-validating-relationships-and-a-bug/truthy_bug.py`<br>`if assignee_id is not None and unknown:` |

## Exercise

**A reviewer check** (`exercise_1_check.py`)

- Given: reviewers = {1: 'Ada'}
- Task: write check_reviewer that raises ValueError('Reviewer not found') for an unknown id but accepts None, then print the result for None, 1 and 5
- Expected: `ok / ok / Reviewer not found` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-06/04-validating-relationships-and-a-bug/exercise_1_check.py
reviewers = {1: "Ada"}

def check_reviewer(reviewer_id: int | None):
    """Raise if the reviewer is unknown."""
    unknown = reviewer_id not in reviewers

    if reviewer_id is not None and unknown:
        raise ValueError("Reviewer not found")

for reviewer_id in [None, 1, 5]:
    try:
        check_reviewer(reviewer_id)
        print("ok")
    except ValueError as error:
        print(error)
```

</details>

## Recap

1. **Why is a five hundred the wrong answer for a name of null, and a four twenty two the right one?**
   Five hundred says the server broke. The request was wrong, and four twenty two says so, with details.
2. **Why do we check the assignee before saving the task?**
   So a bad assignee never reaches the database, and the client gets a clear four twenty two.
3. **What's the difference between the field is missing and the field is null, in a PATCH body?**
   Missing means leave it alone. Null means erase it.

## Try it

Patch slash tasks slash one with a due date of null. It's allowed, because a task may have no due date. Compare it with a title of null.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
