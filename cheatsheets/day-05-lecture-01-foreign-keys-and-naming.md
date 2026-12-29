# Day 5, Lecture 1: Foreign keys and naming conventions for SQLite

*FastAPI in 14 Days · Day 5 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Prepare SQLite for related tables: switch foreign keys on for every connection, and name every constraint.

## Key ideas

- SQLite ignores foreign keys until each connection runs `PRAGMA foreign_keys=ON`.
- `event.listen(engine, "connect", enable_sqlite_foreign_keys)` runs it on every new connection.
- `MetaData(naming_convention={...})` names constraints for you, with keys `fk`, `uq`, `ix`, `ck` and `pk`.
- Alembic's batch mode copies a SQLite table and finds its constraints by name.
- Without the PRAGMA, a task pointing at project 999 would be saved.

## Commands

```bash
mkdir -p practice/day-05/01-foreign-keys-and-naming
python practice/day-05/01-foreign-keys-and-naming/example_d05_l01_01.py
python practice/day-05/01-foreign-keys-and-naming/example_d05_l01_02.py
python practice/day-05/01-foreign-keys-and-naming/event_bug.py
python practice/day-05/01-foreign-keys-and-naming/convention_bug.py
python practice/day-05/01-foreign-keys-and-naming/exercise_1_unique.py
PYTHONPATH=. python practice/day-05/01-foreign-keys-and-naming/check_fk.py
```

## Examples

### `example_d05_l01_01.py`: SQLite ignores foreign keys until each connection switches them on

```python
# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/example_d05_l01_01.py
import sqlite3

# sqlite3.connect(p) opens database p; :memory: is RAM.
connection = sqlite3.connect(":memory:")
connection.execute(
    "create table projects"
    " (id integer primary key)"
)

# references projects(id) makes a foreign key.
connection.execute(
    "create table tasks (id integer primary key,"
    " project_id integer"
    " references projects(id))"
)
INSERT = (
    "insert into tasks (project_id)"
    " values (999)"
)
connection.execute(INSERT)
print("saved without a project")

# This PRAGMA makes SQLite check foreign keys.
connection.execute("PRAGMA foreign_keys=ON")

try:
    connection.execute(INSERT)

# IntegrityError: a database rule was broken:
except sqlite3.IntegrityError as error:
    print(error)
```

Output:

```text
saved without a project
```

Saved without a project, then: foreign key constraint failed. SQLite only checks foreign keys when the connection asks it to, and it must ask on every new connection.

### `example_d05_l01_02.py`: a naming convention names constraints for you

```python
# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/example_d05_l01_02.py
from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy import MetaData, Table

FK = "fk_%(table_name)s_%(column_0_name)s"
FK += "_%(referred_table_name)s"

# MetaData(naming_convention=d) names constraints by d.
metadata = MetaData(naming_convention={"fk": FK})

# Table(name, metadata, *columns) describes one.
Table(
    "projects",
    metadata,
    Column("id", Integer, primary_key=True),
)

# ForeignKey("projects.id") points to a projects row.
PROJECT = ForeignKey("projects.id")
tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("project_id", PROJECT),
)
fks = tasks.foreign_key_constraints
print([fk.name for fk in fks])
```

Output:

```text
['fk_tasks_project_id_projects']
```

f k, tasks, project id, projects. Alembic's batch mode, which SQLite needs to change a table, can only work with constraints that have names. The convention names them all.

## Workbase: what this lecture adds

### `check_fk.py`: asks the real database whether foreign keys are on

```python
# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/check_fk.py
from sqlalchemy import text
from app.core.database import engine

with engine.connect() as connection:
    # text(sql) wraps raw SQL for SQLAlchemy.
    query = text("PRAGMA foreign_keys")
    print(connection.execute(query).scalar())
```

### `app/core/database.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/database.py
from collections.abc import Iterator
from sqlalchemy import (
    MetaData,
    create_engine,
    event,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Session,
    sessionmaker,
)
from app.core.config import settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": (
        "fk_%(table_name)s_%(column_0_name)s"
        "_%(referred_table_name)s"
    ),
    "pk": "pk_%(table_name)s",
}

# SQLite only: FastAPI uses several threads, and SQLite refuses to share a connection between threads by default.
connect_args = (
    {"check_same_thread": False}

    if settings.database_url.startswith("sqlite")
    else {}
)
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
)
# sessionmaker(bind=engine) makes a session per call.
SessionLocal = sessionmaker(
    bind=engine, autoflush=False
)

def enable_sqlite_foreign_keys(
    dbapi_connection, connection_record
) -> None:
    """Make SQLite check foreign keys."""
    # A cursor runs raw SQL on the connection.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

if settings.database_url.startswith("sqlite"):
    # event.listen(e, "connect", f) calls f per connection.
    event.listen(
        engine,
        "connect",
        enable_sqlite_foreign_keys,
    )
# DeclarativeBase: the parent class of table models:
class Base(DeclarativeBase):
    """The parent of every table model."""
    metadata = MetaData(
        naming_convention=NAMING_CONVENTION
    )

def get_db() -> Iterator[Session]:
    """One session per request, always closed."""
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
```

## Validate

```bash
PYTHONPATH=. python practice/day-05/01-foreign-keys-and-naming/check_fk.py
```

Expected:

```text
1
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The event is called connect | `sqlalchemy.exc.InvalidRequestError: No such event 'connected' for target 'Engine(sqlite://` | `event.listen(engine, "connected", on_connect)` | `# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/event_bug.py`<br>`event.listen(engine, "connect", on_connect)` |
| The convention's keys are short codes: fk, uq, ix, ck, pk | `[None]` | `convention = {"foreign_key": FK}` | `# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/convention_bug.py`<br>`convention = {"fk": FK}` |

## Exercise

**Name a unique constraint** (`exercise_1_unique.py`)

- Given: a table users with an email column that must be unique
- Task: give MetaData the convention uq: uq_%(table_name)s_%(column_0_name)s and print the unique constraint's name
- Expected: `uq_users_email` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-05/01-foreign-keys-and-naming/exercise_1_unique.py
from sqlalchemy import Column, Integer, MetaData
from sqlalchemy import String, Table
from sqlalchemy import UniqueConstraint

UQ = "uq_%(table_name)s_%(column_0_name)s"
metadata = MetaData(naming_convention={"uq": UQ})
users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("email", String(255)),
    # UniqueConstraint(col) allows each value once.
    UniqueConstraint("email"),
)

for constraint in users.constraints:
    # isinstance(x, T) asks whether x is a T:
    if isinstance(constraint, UniqueConstraint):
        print(constraint.name)
```

</details>

## Recap

1. **What would happen without PRAGMA foreign keys ON if you saved a task for project nine nine nine?**
   SQLite would save it, pointing at a project that doesn't exist.
2. **Why does Alembic's batch mode need named constraints?**
   Batch mode copies the table and recreates its constraints, and it finds them by name.

## Try it

Put a hash in front of the event listen line in database dot P Y, run the check, and see zero. Then remove the hash.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
