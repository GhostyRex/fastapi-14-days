# Day 4: SQLite, SQLAlchemy and Alembic

**Today's working output:** projects are saved in a real database. They survive a server restart, and the database is built by a migration.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Today you replace the in-memory dictionary with a SQLite database file. Three tools do the work:

- **SQLite**: a database that is just a file (`workbase.db`). Nothing to install.
- **SQLAlchemy**: lets you work with database rows as Python objects.
- **Alembic**: builds and changes the database structure through versioned migrations.

You will not need to keep a server running for the first three lectures.

---

## Lecture 1: The database connection (about 12 min)

The database address comes from settings, like everything else. Today it points at a SQLite file. Later it can point at PostgreSQL with no code change.

Update `requirements.txt` and install:

<!-- file: requirements.txt -->
```
fastapi==0.166.0
uvicorn[standard]==0.56.0
pydantic-settings==2.16.4
pytest==9.2.0
httpx==0.29.0
sqlalchemy==2.1.10
```

```bash
pip install -r requirements.txt
```

Replace `app/core/config.py`:

<!-- file: app/core/config.py -->
```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
```

Replace `.env.example`, then copy it over your `.env` (so far your `.env` only held the example values):

<!-- file: .env.example -->
```
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
```

```bash
cp .env.example .env
```

Create `app/core/database.py`:

<!-- file: app/core/database.py -->
```python
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# SQLite only: FastAPI uses several threads, and SQLite refuses to share a connection between threads by default.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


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
python -c "from sqlalchemy import text; from app.core.database import engine; c = engine.connect(); print(c.execute(text('select 1')).scalar()); c.close()"
```
Expected: `1`.

**Recap**
1. What is the engine, and what is a session?
2. Why does `get_db` close the session in a `finally` block?
3. Why is `check_same_thread=False` only added for SQLite?

**Try it:** run `ls` and find the new `workbase.db` file. Your database is that single file.

---

## Lecture 2: The Project model (about 12 min)

A model is a Python class that describes a table.

Create `app/models/project.py`:

<!-- file: app/models/project.py -->
```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), default=None)
    status: Mapped[str] = mapped_column(String(20), default="active")
    internal_note: Mapped[str] = mapped_column(String(200), default="created via api")
```

Make `app/models/__init__.py` import every model. Alembic uses this to find all your tables:

<!-- file: app/models/__init__.py -->
```python
from app.models.project import Project  # noqa: F401
```

**Validate**
```bash
python -c "from app.core.database import Base; import app.models; print(list(Base.metadata.tables))"
```
Expected: `['projects']`.

**Recap**
1. What does `Mapped[str | None]` mean for the column?
2. Why is `internal_note` still in the model? Which Day 3 tool hides it from responses?

**Try it:** add `Mapped[str]` and `mapped_column` to a throwaway attribute, run the validate command, then remove it.

---

## Lecture 3: Migrations with Alembic (about 15 min)

The model describes the table, but nothing has created it yet. A migration is a small versioned script that changes the database. Alembic can write it for you by comparing your models with the database.

Update `requirements.txt` and install:

<!-- file: requirements.txt -->
```
fastapi==0.166.0
uvicorn[standard]==0.56.0
pydantic-settings==2.16.4
pytest==9.2.0
httpx==0.29.0
sqlalchemy==2.1.10
alembic==1.20.1
```

```bash
pip install -r requirements.txt
alembic init alembic
```

This creates `alembic.ini` and an `alembic/` folder. Replace `alembic/env.py` so that Alembic reads the database address from your settings and knows your models. The line `render_as_batch=True` matters for SQLite: SQLite cannot alter tables freely, so Alembic must rebuild the table in a "batch".

<!-- file: alembic/env.py -->
```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import models  # noqa: F401  (loads every model so Base knows its tables)
from app.core.config import settings
from app.core.database import Base

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

Now generate the first migration and apply it:

```bash
alembic revision --autogenerate -m "create projects table"
alembic upgrade head
```

A new file appeared in `alembic/versions/`. Open it and read its `upgrade()` and `downgrade()` functions. You never have to write these by hand for simple changes.

**Validate**
```bash
python -c "from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))"
```
Expected: `['alembic_version', 'projects']`. The `alembic_version` table is how Alembic remembers which migration the database is on.

**Recap**
1. Why do we use migrations instead of creating tables in code?
2. What does `alembic upgrade head` do on a database that does not exist yet?
3. Why `render_as_batch=True` for SQLite?

**Try it:** delete `workbase.db`, run `alembic upgrade head`, and run the validate command again. The database is rebuilt from scratch.

---

## Lecture 4: Using the database in your endpoints (about 15 min)

Now the routes read and write the database through a session. First, tell Pydantic it may read from database objects, not only from dictionaries.

Replace `app/schemas/project.py` (the only change is `ConfigDict` on `ProjectRead`):

<!-- file: app/schemas/project.py -->
```python
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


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
```

Replace `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate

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


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, db: DbSession):
    return _find(db, project_id)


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
```

`Depends(get_db)` is dependency injection: FastAPI calls `get_db` for every request and hands the session to your function. You will use this pattern for the rest of the course.

**Validate** (start from an empty database, so stop any running server first)
```bash
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
```
In a second terminal:
```bash
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
```
Expected: `{"id":1,"name":"Alpha","description":null,"status":"active"}`.

Now stop the server with Ctrl+C, start it again with the same `uvicorn` command, and run:
```bash
curl -s http://127.0.0.1:8000/projects
```
Expected: `[{"id":1,"name":"Alpha","description":null,"status":"active"}]`. The project survived the restart. In memory it would have been lost.

Your old tests are now broken on purpose: they reset a dictionary that no longer exists. Lecture 5 fixes that.

**Recap**
1. What does `db.commit()` do, and what happens to your change if you forget it?
2. Why does `ProjectRead` need `from_attributes=True` now?
3. What is the difference between `db.get(Project, id)` and `select(Project)`?

**Try it:** create two more projects, restart the server and list them. Then delete `workbase.db` and `alembic upgrade head` to start clean again.

---

## Lecture 5: Tests on a temporary database (about 12 min)

Tests must never touch your real data. We give every test its own empty database in memory, and tell FastAPI to use it instead of `get_db`. This works because the session comes in through `Depends`. This is called a dependency override.

Replace `tests/conftest.py`:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()
```

The other test files do not change.

**Validate** (the first command prints how many projects are in your real database)
```bash
rm -f workbase.db && alembic upgrade head
python -c "from sqlalchemy import text; from app.core.database import engine; c = engine.connect(); print(c.execute(text('select count(*) from projects')).scalar()); c.close()"
python -m pytest -q
python -c "from sqlalchemy import text; from app.core.database import engine; c = engine.connect(); print(c.execute(text('select count(*) from projects')).scalar()); c.close()"
```
Expected: `0`, then a final test line starting with `5 passed`, then `0` again. The tests created projects, but none reached your real database.

**Recap**
1. Why does the test engine use `sqlite://` (in memory) and `StaticPool`?
2. What would happen to your real data if the tests used `get_db`?
3. Why can we override `get_db` without changing any route?

**Try it:** comment out the line `app.dependency_overrides[get_db] = override_get_db`, run the tests, then check the count of projects in `workbase.db`. Put the line back and reset the database.

---

## Daily exercise

Add a `created_at` column to `Project` that records when it was created. Do it with a new migration, not by editing the first one:

```bash
alembic revision --autogenerate -m "add created_at to projects"
alembic upgrade head
```

Hint: `mapped_column(DateTime, server_default=func.now())`. Because the table already exists, SQLite needs a default for existing rows. Alembic's batch mode will rebuild the table for you.

## Daily challenge

Write two tests using the temporary database:
- `PATCH` changes only the fields you send
- `DELETE` followed by `GET` returns 404

## Done when

- Projects survive restarting the server
- `rm -f workbase.db && alembic upgrade head` builds the database from empty
- `python -m pytest` passes and tests do not touch `workbase.db`
- Your work is committed. Run `scripts/student-finish-day.sh 4`.
