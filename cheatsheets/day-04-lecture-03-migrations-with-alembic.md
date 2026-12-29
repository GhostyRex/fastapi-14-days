# Day 4, Lecture 3: Migrations with Alembic

*FastAPI in 14 Days · Day 4 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Create the real table with an Alembic migration, the history of every change to the database.

## Key ideas

- `alembic init alembic`, then point `env.py` at the settings' URL and at `Base.metadata`.
- `alembic revision --autogenerate -m '...'` compares the models with the database and writes a migration.
- Base only knows models that have been imported: `env.py` imports `app.models`.
- `alembic upgrade head` runs every migration not yet applied; it creates the file if it doesn't exist.
- A wrong database path makes SQLite silently create a new, empty file.

## Commands

```bash
mkdir -p practice/day-04/03-migrations-with-alembic
python practice/day-04/03-migrations-with-alembic/example_d04_l03_01.py
alembic init alembic
alembic revision --autogenerate -m 'create projects table' --rev-id 0001
alembic upgrade head
PYTHONPATH=. python practice/day-04/03-migrations-with-alembic/import_bug.py
PYTHONPATH=. python practice/day-04/03-migrations-with-alembic/url_bug.py
rm -f workbas.db
PYTHONPATH=. python practice/day-04/03-migrations-with-alembic/exercise_1_tables.py
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

## Examples

### `example_d04_l03_01.py`: the model describes a table; the database may not have it yet

```python
# path: fastapi-in-14-days/practice/day-04/03-migrations-with-alembic/example_d04_l03_01.py
# inspect(engine) asks the database what it holds.
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Tag(Base):
    """A tag: one row of the tags table."""
    __tablename__ = "tags"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

engine = create_engine("sqlite://")
print(inspect(engine).get_table_names())
Base.metadata.create_all(engine)
print(inspect(engine).get_table_names())
```

Output:

```text
[]
['tags']
```

Empty, then tags. A model is a description; something has to create the table. For a real app, that's Alembic, because it can also change tables later without losing the data.

## Workbase: what this lecture adds

### `alembic/env.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/alembic/env.py
from logging.config import fileConfig
from alembic import context
from sqlalchemy import engine_from_config, pool

# Importing app.models registers every table on Base.
from app import models
from app.core.config import settings
from app.core.database import Base

config = context.config
config.set_main_option(
    "sqlalchemy.url", settings.database_url
)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Write the migrations' SQL, offline."""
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
    """Run the migrations on the database."""
    connectable = engine_from_config(
        config.get_section(
            config.config_ini_section, {}
        ),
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

## Validate

```bash
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

Expected:

```text
['alembic_version', 'projects']
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Base only knows the models that have been imported |  |  | `# path: fastapi-in-14-days/practice/day-04/03-migrations-with-alembic/import_bug.py`<br>`import app.models` |
| SQLite silently creates a new, empty file for a wrong path |  | `engine = create_engine("sqlite:///./workbas.db")` | `# path: fastapi-in-14-days/practice/day-04/03-migrations-with-alembic/url_bug.py`<br>`engine = create_engine("sqlite:///./workbase.db")` |

## Exercise

**Count the columns** (`exercise_1_tables.py`)

- Given: the real workbase.db, after the upgrade
- Task: print the names of the columns of the projects table, using inspect
- Expected: `['id', 'name', 'description', 'status', 'internal_note']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-04/03-migrations-with-alembic/exercise_1_tables.py
from sqlalchemy import inspect
from app.core.database import engine

columns = inspect(engine).get_columns("projects")
print([column["name"] for column in columns])
```

</details>

## Recap

1. **Why use a migration instead of create all?**
   A migration can change existing tables later without losing data, and the history shows every change.
2. **What does alembic upgrade head do on a database that doesn't exist yet?**
   It creates the database file, then runs every migration from the first.

## Try it

Delete workbase dot D B, run alembic upgrade head, and run the validate command again. The database is rebuilt from scratch.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
