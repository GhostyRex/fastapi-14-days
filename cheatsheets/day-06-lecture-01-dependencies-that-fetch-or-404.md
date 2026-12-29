# Day 6, Lecture 1: Dependencies that fetch a record or return 404

*FastAPI in 14 Days · Day 6 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Move "find the project or answer 404" into a dependency, so every route gets a real project.

## Key ideas

- `get_project_or_404(project_id: int, db: DbSession)` raises `HTTPException(404)` or returns the project.
- `ProjectDep = Annotated[Project, Depends(get_project_or_404)]`: a route takes `project: ProjectDep`.
- A dependency's parameters follow the same rules as a route's: `project_id` comes from the path.
- A dependency must raise, not return `None`, when the record is missing.
- The tests don't change: they describe the same behaviour.

## Commands

```bash
mkdir -p practice/day-06/01-dependencies-that-fetch-or-404
python practice/day-06/01-dependencies-that-fetch-or-404/example_d06_l01_01.py
python practice/day-06/01-dependencies-that-fetch-or-404/param_bug.py
python practice/day-06/01-dependencies-that-fetch-or-404/none_bug.py
python practice/day-06/01-dependencies-that-fetch-or-404/exercise_1_dependency.py
rm -f workbase.db && alembic upgrade head
python -m pytest -q
```

## Examples

### `example_d06_l01_01.py`: a dependency fetches the record, or answers 404 for the route

```python
# path: fastapi-in-14-days/practice/day-06/01-dependencies-that-fetch-or-404/example_d06_l01_01.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi import HTTPException
from fastapi.testclient import TestClient

app = FastAPI()
items = {1: "pen"}

def get_item_or_404(item_id: int) -> str:
    """The item with this id, or a 404."""

    if item_id not in items:
        raise HTTPException(404, "Item not found")
    return items[item_id]

Item = Annotated[str, Depends(get_item_or_404)]

@app.get("/items/{item_id}")
def read_item(item: Item) -> dict:
    """Give the item."""
    return {"item": item}

client = TestClient(app)
print(client.get("/items/1").json())
print(client.get("/items/2").json())
```

Output:

```text
{'item': 'pen'}
{'detail': 'Item not found'}
```

The pen, then item not found. When the dependency raises, the route function never runs at all. One check, in one place, for every route that uses it.

## Workbase: what this lecture adds

### `app/dependencies.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/dependencies.py
from typing import Annotated
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.project import Project

DbSession = Annotated[Session, Depends(get_db)]

def get_project_or_404(
    project_id: int, db: DbSession
) -> Project:
    """The project in the path, or a 404."""
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project
ProjectDep = Annotated[
    Project, Depends(get_project_or_404)
]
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
from app.models.task import Task
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectRead,
    ProjectUpdate,
)
from app.schemas.task import TaskCreate, TaskRead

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

@router.post(
    "/{project_id}/tasks",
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
```

## Validate

```bash
rm -f workbase.db && alembic upgrade head
```

Expected:

```text
INFO  [alembic.runtime.migration] Context impl SQLiteImpl.
INFO  [alembic.runtime.migration] Will assume non-transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, create projects table
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002, add users workspaces memberships tasks
```

```bash
python -m pytest -q
```

Expected:

```text
.........                                                                [100%]
9 passed in 0.16s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A dependency's parameters follow the same rules as a route's | `422` | `def get_item_or_404(id: int) -> str:`<br>`if id not in items:`<br>`return items[id]` | `# path: fastapi-in-14-days/practice/day-06/01-dependencies-that-fetch-or-404/param_bug.py`<br>`def get_item_or_404(item_id: int) -> str:`<br>`if item_id not in items:`<br>`return items[item_id]` |
| A dependency must raise, not return None, when the record is missing | `AttributeError: 'NoneType' object has no attribute 'upper'` | `return None` | `# path: fastapi-in-14-days/practice/day-06/01-dependencies-that-fetch-or-404/none_bug.py`<br>`raise HTTPException(404, "Item not found")` |

## Exercise

**User or 404** (`exercise_1_dependency.py`)

- Given: users = {1: 'Ada'}
- Task: write get_user_or_404 and use it in GET /users/{user_id}; print the JSON for user 1 and the status code for user 2
- Expected: `{'name': 'Ada'} / 404` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-06/01-dependencies-that-fetch-or-404/exercise_1_dependency.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi import HTTPException
from fastapi.testclient import TestClient

app = FastAPI()
users = {1: "Ada"}

def get_user_or_404(user_id: int) -> str:
    """The user with this id, or a 404."""

    if user_id not in users:
        raise HTTPException(404, "User not found")
    return users[user_id]

User = Annotated[str, Depends(get_user_or_404)]

@app.get("/users/{user_id}")
def read_user(name: User) -> dict:
    """Give the user's name."""
    return {"name": name}

client = TestClient(app)
print(client.get("/users/1").json())
print(client.get("/users/2").status_code)
```

</details>

## Recap

1. **Where does project id in get project or four oh four come from?**
   From the path. The dependency's parameter has the same name as the path's, so FastAPI fills it in.
2. **What happens to the route function when the dependency raises HTTPException?**
   It never runs. FastAPI answers with the error straight away.
3. **Why is it better to write the four oh four check once?**
   Every route behaves the same, and a change happens in one place.

## Try it

Start the server, and in slash docs call get slash projects slash nine nine nine, and put slash projects slash nine nine nine. Both give the same four oh four, from one place.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
