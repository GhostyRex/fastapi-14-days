# Day 6, Lecture 3: Read, update and delete a task

*FastAPI in 14 Days · Day 6 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Read, change and delete one task, and keep required fields from being erased.

## Key ideas

- `title: str = None` in an update schema: may be left out, may not be sent as `null`.
- `str | None` would let a client erase a required field with `null`.
- Apply only the sent fields: `for key, value in changes.items(): setattr(task, key, value)`.
- A delete is a change too: `db.delete(task)`, then `db.commit()`.
- A status that isn't in `TaskStatus` is a 422.

## Commands

```bash
mkdir -p practice/day-06/03-read-update-delete-a-task
python practice/day-06/03-read-update-delete-a-task/example_d06_l03_01.py
python practice/day-06/03-read-update-delete-a-task/null_bug.py
python practice/day-06/03-read-update-delete-a-task/delete_bug.py
rm -f tasks.db
python practice/day-06/03-read-update-delete-a-task/exercise_1_unset.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-06/03-read-update-delete-a-task/alpha.json http://127.0.0.1:8000/projects
curl -s -o /dev/null --json @practice/day-06/03-read-update-delete-a-task/one.json http://127.0.0.1:8000/projects/1/tasks
curl -s -X PATCH --json @practice/day-06/03-read-update-delete-a-task/in-progress.json http://127.0.0.1:8000/tasks/1
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH --json @practice/day-06/03-read-update-delete-a-task/finished.json http://127.0.0.1:8000/tasks/1
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/tasks/999
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://127.0.0.1:8000/tasks/1
```

## Examples

### `example_d06_l03_01.py`: str = None: may be left out, may not be sent as null

```python
# path: fastapi-in-14-days/practice/day-06/03-read-update-delete-a-task/example_d06_l03_01.py
from pydantic import BaseModel, ValidationError

class TaskUpdate(BaseModel):
    """What a client may change in a task."""
    title: str = None

print(TaskUpdate().model_dump(exclude_unset=True))

try:
    TaskUpdate(title=None)
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

Output:

```text
{}
Input should be a valid string
```

An empty dictionary, then: input should be a valid string. Left out, the field is unset and skipped. Sent as null, it's rejected. A task's title may stay as it is, but it may never be erased.

## Workbase: what this lecture adds

### `alpha.json`: a request body

```json
{"name": "Alpha"}
```

### `one.json`: a request body

```json
{"title": "One"}
```

### `in-progress.json`: a request body

```json
{"status": "in_progress"}
```

### `finished.json`: a request body

```json
{"status": "finished"}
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
curl -s -o /dev/null --json @practice/day-06/03-read-update-delete-a-task/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text

```

```bash
curl -s -o /dev/null --json @practice/day-06/03-read-update-delete-a-task/one.json http://127.0.0.1:8000/projects/1/tasks
```

Expected:

```text

```

```bash
curl -s -X PATCH --json @practice/day-06/03-read-update-delete-a-task/in-progress.json http://127.0.0.1:8000/tasks/1
```

Expected:

```text
{"id":1,"project_id":1,"title":"One","description":null,"status":"in_progress","priority":"medium","assignee_id":null,"due_date":null}
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH --json @practice/day-06/03-read-update-delete-a-task/finished.json http://127.0.0.1:8000/tasks/1
```

Expected:

```text
422
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/tasks/999
```

Expected:

```text
404
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://127.0.0.1:8000/tasks/1
```

Expected:

```text
204
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Str | None lets a client erase a required field | `True` | `title: str \| None = None` | `# path: fastapi-in-14-days/practice/day-06/03-read-update-delete-a-task/null_bug.py`<br>`title: str = None` |
| A delete is a change too: commit it | `1` |  | `# path: fastapi-in-14-days/practice/day-06/03-read-update-delete-a-task/delete_bug.py` |

## Exercise

**Three cases** (`exercise_1_unset.py`)

- Given: a model with note: str | None = None
- Task: print the result of model_dump(exclude_unset=True) for no note, for note=None, and for note='hi'
- Expected: `{} / {'note': None} / {'note': 'hi'}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-06/03-read-update-delete-a-task/exercise_1_unset.py
from pydantic import BaseModel

class Change(BaseModel):
    """A change to a note."""
    note: str | None = None

missing = Change()
null = Change(note=None)
value = Change(note="hi")

for change in [missing, null, value]:
    print(change.model_dump(exclude_unset=True))
```

</details>

## Recap

1. **Why is title typed str in TaskUpdate, but description typed str or None?**
   A task must always have a title, so null is refused. A description may be erased.
2. **What does exclude unset do when a client sends only a status of done?**
   It keeps only status, so nothing else changes.
3. **Who rejected the status finished, and where is the list of allowed values defined?**
   pydantic, because TaskStatus, the enum in the task schemas, doesn't include it.

## Try it

Start the server, and in slash docs, patch slash tasks slash one with a title of null. Read the error.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
