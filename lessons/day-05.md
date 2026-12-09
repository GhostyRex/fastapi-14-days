# Day 5: Models and relationships

**Today's working output:** the full Workbase table structure built by migrations, and two new endpoints: create a task in a project, and see a project with its tasks nested inside.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Workbase has users, workspaces, memberships, projects and tasks. Today you model all of them and connect them with relationships.

```
User ---< Membership >--- Workspace ---< Project ---< Task
```

A **membership** links one user to one workspace and carries a role. That is how many users belong to many workspaces: a many-to-many relationship built from two one-to-many relationships.

---

## Lecture 1: Foreign keys and naming conventions for SQLite (about 10 min)

Two SQLite details cause hours of pain if you do not know them:

1. **SQLite ignores foreign keys unless you switch them on for every connection.** Without this, you could save a task for a project that does not exist.
2. **SQLite cannot alter tables freely.** Alembic works around this in "batch mode", and batch mode needs every constraint to have a name. A naming convention gives every constraint a predictable name automatically.

Replace `app/core/database.py`:

<!-- file: app/core/database.py -->
```python
from collections.abc import Iterator

from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# SQLite only: FastAPI uses several threads, and SQLite refuses to share a connection between threads by default.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """SQLite ignores foreign keys unless every new connection turns them on."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


if settings.database_url.startswith("sqlite"):
    event.listen(engine, "connect", enable_sqlite_foreign_keys)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def get_db() -> Iterator[Session]:
    """Give each request its own database session, and always close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**Validate**
```bash
python -c "from sqlalchemy import text; from app.core.database import engine; c = engine.connect(); print(c.execute(text('PRAGMA foreign_keys')).scalar()); c.close()"
```
Expected: `1`. (Without the event listener it would print `0`.)

**Recap**
1. What would happen without `PRAGMA foreign_keys=ON` if you saved a task for project 999?
2. Why does Alembic's batch mode need named constraints?

**Try it:** comment out the `event.listen` line, run the validate command, and see `0`. Put it back.

---

## Lecture 2: The models and their relationships (about 15 min)

Each model class describes a table. A `ForeignKey` is the column in the database. A `relationship()` is the Python-side shortcut: `project.tasks` gives you the project's tasks without writing a query.

`back_populates` connects both sides, so `task.project` and `project.tasks` always agree. `cascade="all, delete-orphan"` means: when a project is deleted, its tasks are deleted too.

Create `app/models/user.py`:

<!-- file: app/models/user.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
```

Create `app/models/workspace.py`:

<!-- file: app/models/workspace.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    projects: Mapped[list["Project"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
```

Create `app/models/membership.py`. The unique constraint means a user can join a workspace only once:

<!-- file: app/models/membership.py -->
```python
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("user_id", "workspace_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"))
    role: Mapped[str] = mapped_column(String(20), default="member")

    user: Mapped["User"] = relationship(back_populates="memberships")
    workspace: Mapped["Workspace"] = relationship(back_populates="memberships")
```

Replace `app/models/project.py`. A project now belongs to a workspace (optional until Day 9, when authorization arrives) and has tasks. If you did the Day 4 exercise, you already have `created_at`:

<!-- file: app/models/project.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), default=None)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), default=None)
    status: Mapped[str] = mapped_column(String(20), default="active")
    internal_note: Mapped[str] = mapped_column(String(200), default="created via api")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    workspace: Mapped["Workspace | None"] = relationship(back_populates="projects")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
```

Create `app/models/task.py`:

<!-- file: app/models/task.py -->
```python
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(2000), default=None)
    status: Mapped[str] = mapped_column(String(20), default="todo")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="tasks")
```

Replace `app/models/__init__.py` so every model is loaded:

<!-- file: app/models/__init__.py -->
```python
from app.models.membership import Membership  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.task import Task  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.workspace import Workspace  # noqa: F401
```

**Validate**
```bash
python -c "from app.core.database import Base; import app.models; print(sorted(Base.metadata.tables))"
```
Expected: `['memberships', 'projects', 'tasks', 'users', 'workspaces']`.

**Recap**
1. What is the difference between a `ForeignKey` and a `relationship()`?
2. What does `cascade="all, delete-orphan"` on `Project.tasks` do?
3. Why is there a `memberships` table instead of a list of users on each workspace?

**Try it:** find the one place where the many-to-many link between users and workspaces is stored.

---

## Lecture 3: The migration (about 12 min)

The models exist in Python. The database does not have these tables yet. Generate one migration for all of it.

First, put your database at the state Day 4 left it, so Alembic can compare it with the new models:

```bash
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m "add users workspaces memberships tasks"
alembic upgrade head
```

Open the new file in `alembic/versions/`. Four new tables are created. Look for `batch_alter_table` as well: the existing `projects` table needed new columns and a foreign key, and SQLite can only do that by rebuilding the table in a batch. Alembic did it for you.

**Validate**
```bash
python -c "from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))"
```
Expected: `['alembic_version', 'memberships', 'projects', 'tasks', 'users', 'workspaces']`.

**Recap**
1. Why one migration for all four tables and not four?
2. What does `alembic upgrade head` do if you run it twice?

**Try it:** run `alembic downgrade -1`, check that the four new tables are gone, then run `alembic upgrade head` again.

---

## Lecture 4: Tasks in the API, and relationships in responses (about 15 min)

Now the API uses the new structure. You add two things:

- `POST /projects/{project_id}/tasks` creates a task inside a project.
- `GET /projects/{project_id}` returns the project with its tasks nested inside it.

Create `app/schemas/task.py`:

<!-- file: app/schemas/task.py -->
```python
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class TaskStatus(StrEnum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskPriority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    due_date: date | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: int | None = None
    due_date: date | None = None
```

Replace `app/schemas/project.py`. The new part is `ProjectDetail`, a project with a list of tasks:

<!-- file: app/schemas/project.py -->
```python
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.task import TaskRead


class ProjectStatus(StrEnum):
    active = "active"
    archived = "archived"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = ProjectStatus.active


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None
    status: ProjectStatus


class ProjectDetail(ProjectRead):
    tasks: list[TaskRead] = []
```

Replace `app/routers/projects.py`. Two things changed: `get_project` now loads the tasks, and there is a new `create_task` route.

`selectinload` loads all the tasks for the project in one extra query. Without it, reading `project.tasks` would trigger a hidden query per project (the "N+1 problem" shows up when you list many projects and touch each one's tasks). Choosing how related rows load is part of designing a query.

<!-- file: app/routers/projects.py -->
```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.project import Project
from app.models.task import Task
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.task import TaskCreate, TaskRead

router = APIRouter(prefix="/projects", tags=["projects"])

DbSession = Annotated[Session, Depends(get_db)]


def _find(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return db.scalars(select(Project).order_by(Project.id).limit(limit)).all()


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate, db: DbSession):
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: DbSession):
    project = db.scalars(
        select(Project).options(selectinload(Project.tasks)).where(Project.id == project_id)
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(project_id: int, data: ProjectCreate, db: DbSession):
    project = _find(db, project_id)
    for field, value in data.model_dump().items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate, db: DbSession):
    project = _find(db, project_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: DbSession) -> None:
    project = _find(db, project_id)
    db.delete(project)
    db.commit()


@router.post("/{project_id}/tasks", status_code=status.HTTP_201_CREATED, response_model=TaskRead)
def create_task(project_id: int, data: TaskCreate, db: DbSession):
    _find(db, project_id)
    task = Task(project_id=project_id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
```

**Validate** (start from an empty database, so stop any running server first)
```bash
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
```
In a second terminal:
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "Write spec"}'
curl -s http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/projects/999/tasks -H "Content-Type: application/json" -d '{"title": "x"}'
```
Expected:
- `{"id":1,"project_id":1,"title":"Write spec","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}` then `201`
- `{"id":1,"name":"Alpha","description":null,"status":"active","tasks":[{"id":1,"project_id":1,"title":"Write spec","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}]}`
- `404`

**Recap**
1. Where did the `tasks` list in the project response come from? Which line loads it?
2. Why does `create_task` call `_find` before creating the task?
3. What is the N+1 problem in one sentence?

**Try it:** in `/docs`, create a second task, then call `GET /projects/1` and see both tasks nested.

---

## Lecture 5: Foreign keys, cascades and tests (about 15 min)

Let us prove two promises of the database: it refuses an orphan task, and deleting a project removes its tasks. Tests need direct database access for that, so we update the fixtures to give each test an `engine`, a `db` session and a `client`, all sharing one temporary database. Foreign keys are switched on for it too.

Replace `tests/conftest.py`:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.main import app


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
    yield TestClient(app)
    app.dependency_overrides.clear()
```

Create `tests/test_tasks.py`:

<!-- file: tests/test_tasks.py -->
```python
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.task import Task


def _make_project(client, name="Alpha"):
    return client.post("/projects", json={"name": name}).json()["id"]


def test_created_task_appears_nested_in_project(client):
    project_id = _make_project(client)
    response = client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert response.status_code == 201
    project = client.get(f"/projects/{project_id}").json()
    assert [task["title"] for task in project["tasks"]] == ["Write spec"]


def test_task_for_missing_project_returns_404(client):
    response = client.post("/projects/999/tasks", json={"title": "Orphan"})
    assert response.status_code == 404


def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_a_project_deletes_its_tasks(client, db):
    project_id = _make_project(client)
    client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert db.scalars(select(Task)).all() == []
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `9 passed`.

**Recap**
1. Why does `test_foreign_key_is_enforced` use `db` and not `client`?
2. Which line in `Project` makes `test_deleting_a_project_deletes_its_tasks` pass?
3. Why must the test engine also switch foreign keys on?

**Try it:** remove `event.listen(engine, "connect", enable_sqlite_foreign_keys)` from `conftest.py`, run the tests and see which test fails. Put the line back.

---

## Daily exercise

Use the relationship from a Python command. Create a project with two tasks through `/docs`, then run:

```bash
python -c "from app.core.database import SessionLocal; from app.models.project import Project; db = SessionLocal(); p = db.get(Project, 1); print([t.title for t in p.tasks]); db.close()"
```

Change it to also print the project's name and the number of tasks.

## Daily challenge

Write a test proving the same user cannot join the same workspace twice. Create a `User`, a `Workspace` and two `Membership` rows for them with the `db` fixture, and expect an `IntegrityError` on the second commit.

## Done when

- `rm -f workbase.db && alembic upgrade head` builds all tables
- A task created with `POST /projects/{id}/tasks` appears nested in `GET /projects/{id}`
- Foreign keys are enforced, and `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 5`.
