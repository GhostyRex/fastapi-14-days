# Day 5, Lecture 4: Tasks in the API, and relationships in responses

*FastAPI in 14 Days · Day 5 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Create and list tasks inside a project, and return a project with its tasks nested in the answer.

## Key ideas

- A nested schema (`ProjectDetail` with `tasks: list[TaskRead]`) reads related objects.
- Every nested schema needs `from_attributes=True` too.
- `select(Project).options(selectinload(Project.tasks))` loads the tasks before the session closes.
- A relationship must be loaded while the session is open.
- Create a task only after finding its project, so a missing project is a 404, not a database error.

## Commands

```bash
mkdir -p practice/day-05/04-tasks-and-nested-responses
python practice/day-05/04-tasks-and-nested-responses/example_d05_l04_01.py
python practice/day-05/04-tasks-and-nested-responses/example_d05_l04_02.py
python practice/day-05/04-tasks-and-nested-responses/detached_bug.py
python practice/day-05/04-tasks-and-nested-responses/nested_bug.py
python practice/day-05/04-tasks-and-nested-responses/exercise_1_nested.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-05/04-tasks-and-nested-responses/alpha.json http://127.0.0.1:8000/projects
curl -s -w '\n%{http_code}\n' --json @practice/day-05/04-tasks-and-nested-responses/task.json http://127.0.0.1:8000/projects/1/tasks
curl -s http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-05/04-tasks-and-nested-responses/task.json http://127.0.0.1:8000/projects/999/tasks
```

## Examples

### `example_d05_l04_01.py`: a nested schema reads related objects

```python
# path: fastapi-in-14-days/practice/day-05/04-tasks-and-nested-responses/example_d05_l04_01.py
from pydantic import BaseModel, ConfigDict

class TaskRead(BaseModel):
    """What a client sees of a task."""
    model_config = ConfigDict(
        from_attributes=True
    )
    title: str

class ProjectDetail(BaseModel):
    """A project, with its tasks."""
    model_config = ConfigDict(
        from_attributes=True
    )
    name: str
    tasks: list[TaskRead] = []

class Obj:
    """An object with the given attributes."""

    def __init__(self, **fields):
        """Set each field as an attribute."""
        # obj.__dict__ holds obj's attributes by name.
        self.__dict__.update(fields)

plan = Obj(title="Plan")
build = Obj(title="Build")
project = Obj(name="Alpha", tasks=[plan, build])

# Model.model_validate(obj) reads obj into a Model.
detail = ProjectDetail.model_validate(project)
print(detail.model_dump())
```

Output:

```text
{'name': 'Alpha', 'tasks': [{'title': 'Plan'}, {'title': 'Build'}]}
```

Alpha, with its two tasks as dictionaries. model validate read the attributes, and the nested list too. That's what FastAPI does with response model.

### `example_d05_l04_02.py`: selectinload loads related rows before the session closes

```python
# path: fastapi-in-14-days/practice/day-05/04-tasks-and-nested-responses/example_d05_l04_02.py
from sqlalchemy import ForeignKey, String
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column
from sqlalchemy.orm import relationship
from sqlalchemy.orm import selectinload

class Base(DeclarativeBase):
    """The parent of every table model."""

class Project(Base):
    """A project, with its tasks."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    tasks: Mapped[list["Task"]] = relationship()

class Task(Base):
    """A task, in one project."""
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id")
    )
    title: Mapped[str] = mapped_column(String(50))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    project = Project(tasks=[Task(title="Plan")])
    session.add(project)
    session.commit()

with Session(engine) as session:
    # options(selectinload(rel)) loads rel as well.
    load_tasks = selectinload(Project.tasks)
    query = select(Project).options(load_tasks)
    # scalars(query).first() gives one object, or None.
    project = session.scalars(query).first()

print([task.title for task in project.tasks])
```

Output:

```text
['Plan']
```

Plan. The tasks were loaded while the session was open. FastAPI turns the response into JSON after the route returns, so Workbase loads tasks this way.

## Workbase: what this lecture adds

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `task.json`: a valid task

```json
{"title": "Write spec"}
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
    name: str | None = Field(
        default=None, min_length=3, max_length=100
    )
    description: str | None = Field(
        default=None, max_length=500
    )
    status: ProjectStatus | None = None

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

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from typing import Annotated
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.core.database import get_db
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
DbSession = Annotated[Session, Depends(get_db)]

def _find(
    db: Session, project_id: int
) -> Project:


    """The project with this id, or a 404."""
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project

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
    project_id: int,
    data: ProjectCreate,
    db: DbSession,
):
    """Replace a project with the body."""
    project = _find(db, project_id)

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
    project_id: int,
    data: ProjectUpdate,
    db: DbSession,
):
    """Change only the fields that were sent."""
    project = _find(db, project_id)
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
    project_id: int, db: DbSession
) -> None:
    """Delete a project."""
    project = _find(db, project_id)
    db.delete(project)
    db.commit()

@router.post(
    "/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)

def create_task(
    project_id: int,
    data: TaskCreate,
    db: DbSession,
):
    """Add a task to a project."""
    _find(db, project_id)
    task = Task(
        project_id=project_id, **data.model_dump()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A relationship must be loaded while the session is open | `sqlalchemy.orm.exc.DetachedInstanceError: Parent instance <Project at 0x7f1967926d50> is n` | `query = select(Project)` | `# path: fastapi-in-14-days/practice/day-05/04-tasks-and-nested-responses/detached_bug.py`<br>`query = select(Project).options(`<br>`selectinload(Project.tasks)` |
| Every nested schema needs from_attributes too | `    For further information visit https://errors.pydantic.dev/2.14/v/model_type` |  | `# path: fastapi-in-14-days/practice/day-05/04-tasks-and-nested-responses/nested_bug.py` |

## Exercise

**An author's books** (`exercise_1_nested.py`)

- Given: an object author with name Ada and books with titles A and B
- Task: make AuthorDetail with a list of BookRead, and print the validated model as a dictionary
- Expected: `{'name': 'Ada', 'books': [{'title': 'A'}, {'title': 'B'}]}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-05/04-tasks-and-nested-responses/exercise_1_nested.py
from pydantic import BaseModel, ConfigDict

class BookRead(BaseModel):
    """What a client sees of a book."""
    model_config = ConfigDict(
        from_attributes=True
    )
    title: str

class AuthorDetail(BaseModel):
    """An author, with their books."""
    model_config = ConfigDict(
        from_attributes=True
    )
    name: str
    books: list[BookRead] = []

class Obj:
    """An object with the given attributes."""

    def __init__(self, **fields):
        """Set each field as an attribute."""
        self.__dict__.update(fields)

books = [Obj(title="A"), Obj(title="B")]
author = Obj(name="Ada", books=books)
detail = AuthorDetail.model_validate(author)
print(detail.model_dump())
```

</details>

## Recap

1. **Where did the tasks list in the project response come from? Which line loads it?**
   From the tasks relationship, loaded by selectinload in get project.
2. **Why does create task call find before creating the task?**
   So a missing project answers four oh four, instead of a database error.

## Try it

Start the server, create a second task in slash docs, then call get slash projects slash one, and see both tasks nested.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
