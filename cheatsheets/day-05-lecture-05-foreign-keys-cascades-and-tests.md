# Day 5, Lecture 5: Foreign keys, cascades and tests

*FastAPI in 14 Days · Day 5 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test the database rules themselves: foreign keys that refuse bad links, and cascades that delete children.

## Key ideas

- `with pytest.raises(IntegrityError):` passes only when the block raises that error.
- An expected error must be wrapped in `pytest.raises`, or the test fails.
- Fixtures can depend on fixtures: a `session` fixture builds on the database fixture.
- A test asks for a fixture by its exact name.
- Deleting a project and counting its tasks proves the cascade works.

## Commands

```bash
mkdir -p practice/day-05/05-foreign-keys-cascades-and-tests
python practice/day-05/05-foreign-keys-cascades-and-tests/example_d05_l05_01.py
python practice/day-05/05-foreign-keys-cascades-and-tests/example_d05_l05_02.py
python practice/day-05/05-foreign-keys-cascades-and-tests/raises_bug.py
python practice/day-05/05-foreign-keys-cascades-and-tests/fixture_bug.py
python practice/day-05/05-foreign-keys-cascades-and-tests/exercise_1_raises.py
python -m pytest -q
```

## Examples

### `example_d05_l05_01.py`: pytest.raises: the test passes when the error is raised

```python
# path: fastapi-in-14-days/practice/day-05/05-foreign-keys-cascades-and-tests/example_d05_l05_01.py
import pytest

def test_division_by_zero():
    # pytest.raises(E) passes only if E is raised:
    with pytest.raises(ZeroDivisionError):
        1 / 0

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
.                                                                        [100%]
1 passed in 0.01s
exit code 0
```

Zero: the test passed, because the error happened. If the block didn't raise, the test would fail.

### `example_d05_l05_02.py`: fixtures can depend on fixtures

```python
# path: fastapi-in-14-days/practice/day-05/05-foreign-keys-cascades-and-tests/example_d05_l05_02.py
import pytest

@pytest.fixture
def engine():
    """A stand-in engine."""
    return "engine"

@pytest.fixture
def db(engine):
    """A stand-in session on the engine."""
    return f"session on {engine}"

def test_db(db):
    assert db == "session on engine"

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
.                                                                        [100%]
1 passed in 0.01s
exit code 0
```

Zero. Workbase's conftest gets an engine fixture, and both the client and a db fixture use it, so the API and the test see the same database.

## Workbase: what this lecture adds

### `tests/conftest.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import models
from app.core.database import (
    Base,
    enable_sqlite_foreign_keys,
    get_db,
)
from app.main import app

@pytest.fixture
def engine():
    """An empty database in memory."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(
        engine,
        "connect",
        enable_sqlite_foreign_keys,
    )
    Base.metadata.create_all(engine)
    yield engine
    # engine.dispose() closes the engine's connections.
    engine.dispose()

@pytest.fixture
def db(engine):
    """A session for checking rows directly."""
    session = sessionmaker(
        bind=engine, autoflush=False
    )()
    yield session
    session.close()

@pytest.fixture
def client(engine):
    """A test client for the app."""
    TestingSession = sessionmaker(
        bind=engine, autoflush=False
    )

    def override_get_db():
        """A session on the test database."""
        session = TestingSession()

        try:
            yield session
        finally:
            session.close()
    overrides = app.dependency_overrides
    overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
```

### `tests/test_tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tasks.py
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.task import Task

def _make_project(client, name="Alpha"):
    """Create a project; give its id."""
    return client.post(
        "/projects", json={"name": name}
    ).json()["id"]

def test_created_task_appears_nested_in_project(
    client,
):
    project_id = _make_project(client)
    response = client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert response.status_code == 201
    project = client.get(
        f"/projects/{project_id}"
    ).json()
    assert [
        task["title"] for task in project["tasks"]
    ] == ["Write spec"]

def test_task_for_missing_project_returns_404(
    client,
):
    response = client.post(
        "/projects/999/tasks",
        json={"title": "Orphan"},
    )
    assert response.status_code == 404

def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))

    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_project_deletes_its_tasks(
    client, db
):
    project_id = _make_project(client)
    client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert (
        client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Task)).all() == []
```

## Validate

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
| An expected error must be wrapped in pytest.raises | `exit code 1` | `int("five")` | `# path: fastapi-in-14-days/practice/day-05/05-foreign-keys-cascades-and-tests/raises_bug.py`<br>`with pytest.raises(ValueError):`<br>`int("five")` |
| A test asks for a fixture by its exact name | `exit code 1` | `def test_db(session):`<br>`assert session == "session"` | `# path: fastapi-in-14-days/practice/day-05/05-foreign-keys-cascades-and-tests/fixture_bug.py`<br>`def test_db(db):`<br>`assert db == "session"` |

## Exercise

**A missing key** (`exercise_1_raises.py`)

- Given: a dictionary {'a': 1}
- Task: write a test proving that reading the key b raises KeyError, and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-05/05-foreign-keys-cascades-and-tests/exercise_1_raises.py
import pytest

def test_missing_key():
    with pytest.raises(KeyError):
        {"a": 1}["b"]

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why does test foreign key is enforced use db and not client?**
   The API checks the project first and answers four oh four. To test the database's own rule, the test must go round the API.
2. **Which line in Project makes test deleting a project deletes its tasks pass?**
   The tasks relationship, with cascade all, delete orphan.
3. **Why must the test engine also switch foreign keys on?**
   It's a separate SQLite database. Without the listener, it wouldn't enforce foreign keys, and the test would fail.

## Try it

Put a hash in front of the event listen line in conftest, run the tests, and see which test fails. Then remove the hash.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
