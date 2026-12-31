# Day 6, Lecture 2: A router for tasks

*FastAPI in 14 Days · Day 6 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Give tasks their own router, without a prefix, because their paths start differently.

## Key ideas

- `router = APIRouter(tags=["tasks"])` with full paths: `/projects/{project_id}/tasks` and `/tasks/{task_id}`.
- Without a prefix, each path must start with a slash.
- `select(Task).filter_by(project_id=project.id)` uses the model's attribute names.
- Listing the tasks of a project that doesn't exist is a 404, thanks to the dependency.
- A list endpoint returns `[]` when there is nothing to list, never `null`.

## Commands

```bash
mkdir -p practice/day-06/02-a-router-for-tasks
python practice/day-06/02-a-router-for-tasks/example_d06_l02_01.py
python practice/day-06/02-a-router-for-tasks/column_bug.py
python practice/day-06/02-a-router-for-tasks/slash_bug.py
python practice/day-06/02-a-router-for-tasks/exercise_1_two_routers.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/alpha.json http://127.0.0.1:8000/projects
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/one.json http://127.0.0.1:8000/projects/1/tasks
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/two.json http://127.0.0.1:8000/projects/1/tasks
curl -s http://127.0.0.1:8000/projects/1/tasks
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/999/tasks
```

## Examples

### `example_d06_l02_01.py`: a router without a prefix, for paths that start differently

```python
# path: fastapi-in-14-days/practice/day-06/02-a-router-for-tasks/example_d06_l02_01.py
from fastapi import APIRouter, FastAPI

router = APIRouter(tags=["tasks"])

@router.get("/projects/{project_id}/tasks")
def list_tasks(project_id: int) -> list:
    """Give the project's tasks."""
    return []

@router.get("/tasks/{task_id}")
def get_task(task_id: int) -> dict:
    """Give one task."""
    return {"id": task_id}

app = FastAPI()
app.include_router(router)
print(list(app.openapi()["paths"]))
```

Output:

```text
['/projects/{project_id}/tasks', '/tasks/{task_id}']
```

Both paths, exactly as written. Tasks are listed under their project, but read and changed on their own, so no single prefix fits. The tag still groups them in the docs.

## Workbase: what this lecture adds

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `one.json`: a task called One

```json
{"title": "One"}
```

### `two.json`: a task called Two

```json
{"title": "Two"}
```

### `app/routers/tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/tasks.py
from fastapi import APIRouter, status
from sqlalchemy import select
from app.dependencies import DbSession, ProjectDep
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead

router = APIRouter(tags=["tasks"])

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
```

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from typing import Annotated
from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.dependencies import DbSession, ProjectDep
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectRead,
    ProjectUpdate,
)

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
Limit = Annotated[int, Query(ge=1, le=100)]

@router.get("", response_model=list[ProjectRead])

def list_projects(
    db: DbSession,
    limit: Limit = 10,
):
    """Give the projects, up to limit."""
    # order_by(col) sorts the rows; limit(n) keeps n.
    return db.scalars(
        select(Project)
        .order_by(Project.id)
        .limit(limit)
    ).all()

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProjectRead,
)

def create_project(
    data: ProjectCreate, db: DbSession
):

    """Store a new project, with a new id."""
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get(
    "/{project_id}", response_model=ProjectDetail
)

def get_project(project_id: int, db: DbSession):
    """Give one project, or a 404."""
    query = select(Project).options(
        selectinload(Project.tasks)
    )
    # where(condition) keeps the rows that match.
    query = query.where(Project.id == project_id)
    project = db.scalars(query).first()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project

@router.put(
    "/{project_id}", response_model=ProjectRead
)

def replace_project(
    data: ProjectCreate,
    project: ProjectDep,
    db: DbSession,
):
    """Replace a project with the body."""

    for field, value in data.model_dump().items():
        # setattr(obj, name, value) sets obj.name = value.
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project

@router.patch(
    "/{project_id}", response_model=ProjectRead
)
def update_project(
    data: ProjectUpdate,
    project: ProjectDep,
    db: DbSession,
):
    """Change only the fields that were sent."""
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_project(
    project: ProjectDep, db: DbSession
) -> None:
    """Delete a project."""
    db.delete(project)
    db.commit()

```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.routers import projects, tasks

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text

```

```bash
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/one.json http://127.0.0.1:8000/projects/1/tasks
```

Expected:

```text

```

```bash
curl -s -o /dev/null --json @practice/day-06/02-a-router-for-tasks/two.json http://127.0.0.1:8000/projects/1/tasks
```

Expected:

```text

```

```bash
curl -s http://127.0.0.1:8000/projects/1/tasks
```

Expected:

```text
[{"id":1,"project_id":1,"title":"One","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null},{"id":2,"project_id":1,"title":"Two","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}]
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/999/tasks
```

Expected:

```text
404
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Filter_by uses the model's attribute names | `sqlalchemy.exc.InvalidRequestError: None of the FROM clause entities have a property "proj` | `query = select(Task).filter_by(project=1)` | `# path: fastapi-in-14-days/practice/day-06/02-a-router-for-tasks/column_bug.py`<br>`query = select(Task).filter_by(project_id=1)` |
| Without a prefix, each path must start with a slash | `404` | `@router.get("tasks/{task_id}")` | `# path: fastapi-in-14-days/practice/day-06/02-a-router-for-tasks/slash_bug.py`<br>`@router.get("/tasks/{task_id}")` |

## Exercise

**Split the routes** (`exercise_1_two_routers.py`)

- Given: nothing yet
- Task: make a router with prefix /notes and one without a prefix with GET /stats, include both, and print the sorted documented paths
- Expected: `['/notes', '/stats']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-06/02-a-router-for-tasks/exercise_1_two_routers.py
from fastapi import APIRouter, FastAPI

notes = APIRouter(prefix="/notes")
stats = APIRouter()

@notes.get("")
def list_notes() -> list:
    """Give every note."""
    return []

@stats.get("/stats")
def get_stats() -> dict:
    """Give the statistics."""
    return {}

app = FastAPI()
app.include_router(notes)
app.include_router(stats)
print(sorted(app.openapi()["paths"]))
```

</details>

## Recap

1. **Why does the tasks router have no prefix?**
   Its paths start differently: some under slash projects, some under slash tasks.
2. **Why do the route functions stay short, even though a lot happens in a request?**
   The dependencies do the common work: the session, and fetching the project or answering four oh four.

## Try it

Start the server, open slash docs, and use Try it out on list tasks, with project id one.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
