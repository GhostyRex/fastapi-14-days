# Day 4, Lecture 4: Using the database in your endpoints

*FastAPI in 14 Days · Day 4 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Replace the in-memory store with the database: every route gets its own session through `Depends`.

## Key ideas

- `db: Session = Depends(get_db)` gives each request a session and closes it afterwards.
- Saving is `db.add(project)`, `db.commit()`, then `db.refresh(project)` to read the new id.
- Nothing is saved until you commit.
- `db.get(Project, project_id)` finds one row by primary key, or `None`.
- `model_config = ConfigDict(from_attributes=True)` lets a read schema read a model object.

## Commands

```bash
mkdir -p practice/day-04/04-database-in-the-endpoints
python practice/day-04/04-database-in-the-endpoints/example_d04_l04_01.py
python practice/day-04/04-database-in-the-endpoints/example_d04_l04_02.py
python practice/day-04/04-database-in-the-endpoints/commit_bug.py
python practice/day-04/04-database-in-the-endpoints/depends_bug.py
rm -f tags.db
python practice/day-04/04-database-in-the-endpoints/exercise_1_query.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s --json @practice/day-04/04-database-in-the-endpoints/alpha.json http://127.0.0.1:8000/projects
curl -s http://127.0.0.1:8000/projects
```

## Examples

### `example_d04_l04_01.py`: add, commit, refresh: saving an object

```python
# path: fastapi-in-14-days/practice/day-04/04-database-in-the-endpoints/example_d04_l04_01.py
from sqlalchemy import String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Tag(Base):
    """A tag: one row of the tags table."""
    __tablename__ = "tags"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    tag = Tag(name="urgent")
    # session.add(obj) marks obj to be saved at commit.
    session.add(tag)
    print(tag.id)
    session.commit()
    # session.refresh(obj) reloads obj from the database.
    session.refresh(tag)
    print(tag.id, tag.name)
```

Output:

```text
None
1 urgent
```

None, then one urgent. The database gives the id when the row is saved. Workbase's create route does exactly these steps.

### `example_d04_l04_02.py`: Depends gives each request what it needs, and cleans up afterwards

```python
# path: fastapi-in-14-days/practice/day-04/04-database-in-the-endpoints/example_d04_l04_02.py
from typing import Annotated

# Depends(f): FastAPI calls f and passes its result in.
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

def get_value():
    """Give a fresh value; clean up after."""
    yield "fresh"
    print("cleaned up")

app = FastAPI()
Value = Annotated[str, Depends(get_value)]

@app.get("/value")
def read(value: Value) -> dict:
    """Give the value the dependency made."""
    return {"value": value}
print(TestClient(app).get("/value").json())
```

Output:

```text
cleaned up
{'value': 'fresh'}
```

cleaned up first, then the JSON: FastAPI ran the cleanup when the request finished, and the test client returned after that. get D B works the same way.

## Workbase: what this lecture adds

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `app/schemas/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/project.py
from enum import StrEnum
from pydantic import BaseModel, ConfigDict, Field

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
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
)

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
    "/{project_id}", response_model=ProjectRead
)

def get_project(project_id: int, db: DbSession):
    """Give one project, or a 404."""
    return _find(db, project_id)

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
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Nothing is saved until you commit | `0` |  | `# path: fastapi-in-14-days/practice/day-04/04-database-in-the-endpoints/commit_bug.py`<br>`session.commit()` |
| A session must come from a dependency | `fastapi.exceptions.FastAPIError: Invalid args for response field! Hint: check that <class ` | `db: Session,` | `# path: fastapi-in-14-days/practice/day-04/04-database-in-the-endpoints/depends_bug.py`<br>`db: Session = Depends(),` |

## Exercise

**The two newest** (`exercise_1_query.py`)

- Given: nothing yet
- Task: make a Tag table in memory, add tags a, b and c, and print the names of the last two by id, newest first
- Expected: `['c', 'b']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-04/04-database-in-the-endpoints/exercise_1_query.py
from sqlalchemy import String, create_engine
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Tag(Base):
    """A tag: one row of the tags table."""
    __tablename__ = "tags"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    session.add_all([Tag(name=n) for n in "abc"])
    session.commit()
    # col.desc() sorts from the highest value down.
    newest = Tag.id.desc()
    query = select(Tag.name).order_by(newest)
    print(session.scalars(query.limit(2)).all())
```

</details>

## Recap

1. **Why does every route take db as a parameter, instead of one global session?**
   So each request gets its own session, closed afterwards, and requests can't interfere with each other.
2. **What does db dot refresh do after a commit?**
   It reloads the object from the database, with what the database filled in, like the id.

## Try it

Create two more projects, restart the server, and list them. Then delete workbase dot D B, and run alembic upgrade head to start clean again.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
