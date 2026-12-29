# Day 4, Lecture 2: The Project model

*FastAPI in 14 Days · Day 4 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Describe the projects table as a SQLAlchemy model: a class whose attributes are columns.

## Key ideas

- Every model inherits from `Base` (a `DeclarativeBase`), so `Base.metadata` knows its table.
- `__tablename__ = "projects"` names the table; every model needs one.
- `id: Mapped[int] = mapped_column(primary_key=True)`: every table needs a primary key.
- `Mapped[str | None]` makes a column that may hold null.
- The schemas (pydantic) describe the API; the models (SQLAlchemy) describe the database.

## Commands

```bash
mkdir -p practice/day-04/02-the-project-model
python practice/day-04/02-the-project-model/example_d04_l02_01.py
python practice/day-04/02-the-project-model/tablename_bug.py
python practice/day-04/02-the-project-model/key_bug.py
python practice/day-04/02-the-project-model/exercise_1_model.py
python -c 'import app.models; from app.core.database import Base; print(list(Base.metadata.tables))'
```

## Examples

### `example_d04_l02_01.py`: a model is a class; its attributes are columns

```python
# path: fastapi-in-14-days/practice/day-04/02-the-project-model/example_d04_l02_01.py
from sqlalchemy import String, create_engine
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Tag(Base):
    """A tag: one row of the tags table."""
    # __tablename__ names the table in the database.
    __tablename__ = "tags"
    # Mapped[t] = mapped_column(...) declares a column.
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))

engine = create_engine("sqlite://")

# metadata.create_all(engine) makes every known table.
Base.metadata.create_all(engine)

# Session(engine) keeps changes until commit() saves them:
with Session(engine) as session:
    session.add(Tag(name="urgent"))
    session.add(Tag(name="later"))
    session.commit()
    # scalars(select(...)).all() gives a list of values.
    print(session.scalars(select(Tag.name)).all())
    print(session.get(Tag, 1).name)
```

Output:

```text
['urgent', 'later']
urgent
```

Both names, then urgent: session dot get finds a row by its primary key. The database gave the ids, one and two, by itself.

## Workbase: what this lecture adds

### `app/models/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/project.py
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Project(Base):
    """A project: a row of the projects table."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = (
        mapped_column(String(500), default=None)
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )
    internal_note: Mapped[str] = mapped_column(
        String(200), default="created via api"
    )
```

### `app/models/__init__.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/__init__.py
# Importing a model registers its table on Base.
from app.models.project import Project

```

## Validate

```bash
python -c 'import app.models; from app.core.database import Base; print(list(Base.metadata.tables))'
```

Expected:

```text
['projects']
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Every model needs __tablename__ | `sqlalchemy.exc.InvalidRequestError: Class <class '__main__.Tag'> does not have a __table__` |  | `# path: fastapi-in-14-days/practice/day-04/02-the-project-model/tablename_bug.py`<br>`__tablename__ = "tags"` |
| Every table needs a primary key | `sqlalchemy.exc.ArgumentError: Mapper Mapper[Tag(tags)] could not assemble any primary key ` | `nullable=False` | `# path: fastapi-in-14-days/practice/day-04/02-the-project-model/key_bug.py`<br>`primary_key=True` |

## Exercise

**A Note model** (`exercise_1_model.py`)

- Given: nothing yet
- Task: make a Note model with an id and a text up to 200 characters, create the table in memory, add three notes and print how many there are
- Expected: `3` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-04/02-the-project-model/exercise_1_model.py
from sqlalchemy import String, create_engine
from sqlalchemy import func, select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Note(Base):
    """A note: one row of the notes table."""
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    text: Mapped[str] = mapped_column(String(200))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    session.add_all([Note(text=t) for t in "abc"])
    session.commit()
    # func.count() is SQL's COUNT(*).
    count = select(func.count()).select_from(Note)
    print(session.scalar(count))
```

</details>

## Recap

1. **Why does the Project model inherit from Base?**
   So Base's metadata knows the table, and the tools that create tables can find it.
2. **What does Mapped of str or None say about a column?**
   That it holds text and may be empty, so the database allows null there.

## Try it

Add a throwaway attribute with Mapped and mapped column to the model, run the validate command, then remove it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
