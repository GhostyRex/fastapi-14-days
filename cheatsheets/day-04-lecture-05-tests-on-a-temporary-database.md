# Day 4, Lecture 5: Tests on a temporary database

*FastAPI in 14 Days · Day 4 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Run the tests on an in-memory database, so they never touch `workbase.db`.

## Key ideas

- `app.dependency_overrides[get_db] = override` replaces a dependency; the key is the original function.
- `sqlite://` with `poolclass=StaticPool` keeps one in-memory database shared by every session.
- The fixture creates the tables with `Base.metadata.create_all`, and drops them after the test.
- Clear the overrides when a test is done, or they leak into the next one.
- Counting the real database's projects before and after the suite proves it wasn't touched.

## Commands

```bash
mkdir -p practice/day-04/05-tests-on-a-temporary-database
python practice/day-04/05-tests-on-a-temporary-database/example_d04_l05_01.py
python practice/day-04/05-tests-on-a-temporary-database/example_d04_l05_02.py
python practice/day-04/05-tests-on-a-temporary-database/override_key_bug.py
python practice/day-04/05-tests-on-a-temporary-database/clear_bug.py
python practice/day-04/05-tests-on-a-temporary-database/exercise_1_override.py
rm -f workbase.db && alembic upgrade head
python -c 'from sqlalchemy import func, select; from app.core.database import SessionLocal; from app.models import Project; print(SessionLocal().scalar(select(func.count()).select_from(Project)))'
python -m pytest -q
```

## Examples

### `example_d04_l05_01.py`: dependency_overrides replaces a dependency, keyed by the original

```python
# path: fastapi-in-14-days/practice/day-04/05-tests-on-a-temporary-database/example_d04_l05_01.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

def get_source() -> str:
    """Say the value is real."""
    return "real"

def test_source() -> str:
    """Say the value comes from a test."""
    return "test"

app = FastAPI()
Source = Annotated[str, Depends(get_source)]

@app.get("/source")
def source(value: Source) -> dict:
    """Give where the value came from."""
    return {"source": value}

client = TestClient(app)
print(client.get("/source").json())

# overrides[f] = g: FastAPI calls g wherever f was asked for.
app.dependency_overrides[get_source] = test_source
print(client.get("/source").json())
```

Output:

```text
{'source': 'real'}
{'source': 'test'}
```

source test. The key is the original function, and the value is its stand-in. Workbase's tests will swap get D B for a test database the same way.

### `example_d04_l05_02.py`: StaticPool shares one in-memory database

```python
# path: fastapi-in-14-days/practice/day-04/05-tests-on-a-temporary-database/example_d04_l05_02.py
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import StaticPool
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

# StaticPool: one connection, reused for everything.
engine = create_engine(
    "sqlite://", poolclass=StaticPool
)
Base.metadata.create_all(engine)
print(inspect(engine).get_table_names())
```

Output:

```text
['tags']
```

tags. A database in memory lives inside one connection. FastAPI's test client runs the app in another thread, which would get its own connection, and so an empty database. StaticPool keeps one connection for everyone, so the tables are always there.

## Workbase: what this lecture adds

### `tests/conftest.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import models
from app.core.database import Base, get_db
from app.main import app

@pytest.fixture
def client():
    """A test client for the app."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(
        bind=engine, autoflush=False
    )

    def override_get_db():
        """A session on the test database."""
        db = TestingSession()

        try:
            yield db
        finally:
            db.close()
    overrides = app.dependency_overrides
    overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    # engine.dispose() closes the engine's connections.
    engine.dispose()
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
```

```bash
python -c 'from sqlalchemy import func, select; from app.core.database import SessionLocal; from app.models import Project; print(SessionLocal().scalar(select(func.count()).select_from(Project)))'
```

Expected:

```text
0
```

```bash
python -m pytest -q
```

Expected:

```text
.....                                                                    [100%]
5 passed in 0.07s
```

```bash
python -c 'from sqlalchemy import func, select; from app.core.database import SessionLocal; from app.models import Project; print(SessionLocal().scalar(select(func.count()).select_from(Project)))'
```

Expected:

```text
0
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The override's key is the original dependency | `real` | `overrides[test_source] = test_source` | `# path: fastapi-in-14-days/practice/day-04/05-tests-on-a-temporary-database/override_key_bug.py`<br>`overrides[get_source] = test_source` |
| Clear the overrides when a test is done | `test` |  | `# path: fastapi-in-14-days/practice/day-04/05-tests-on-a-temporary-database/clear_bug.py`<br>`app.dependency_overrides.clear()` |

## Exercise

**A fake clock** (`exercise_1_override.py`)

- Given: a dependency get_now returning the real time
- Task: serve GET /now returning it, override it with a function returning 2030-01-01, and print the JSON
- Expected: `{'now': '2030-01-01'}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-04/05-tests-on-a-temporary-database/exercise_1_override.py
from datetime import date
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

def get_now() -> str:
    """Today's date, as text."""
    return date.today().isoformat()

def fake_now() -> str:
    """A date that never changes."""
    return "2030-01-01"

app = FastAPI()
Now = Annotated[str, Depends(get_now)]

@app.get("/now")
def now(today: Now) -> dict:
    """Give today's date."""
    return {"now": today}

app.dependency_overrides[get_now] = fake_now
print(TestClient(app).get("/now").json())
```

</details>

## Recap

1. **What does dependency overrides do?**
   It replaces a dependency with another one. The key is the original, and the value is its stand-in.
2. **Why must the test database use StaticPool?**
   An in-memory SQLite database lives in one connection. StaticPool makes every session share that connection, so the tables are there.

## Try it

Put a hash in front of the dependency overrides line in conftest, run the tests, then count the projects in workbase dot D B. Remove the hash, and rebuild the database with rm and alembic upgrade head.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
