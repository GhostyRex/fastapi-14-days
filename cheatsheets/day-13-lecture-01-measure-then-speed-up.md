# Day 13, Lecture 1: Measure first, then speed up

*FastAPI in 14 Days · Day 13 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Measure the slow tests first, then make password hashing cheap in tests only.

## Key ideas

- `python -m pytest -q --durations=5` lists the five slowest tests.
- Argon2 is slow on purpose; tests need speed, not safety.
- An `autouse=True` fixture applies to every test without being asked for.
- `monkeypatch.setattr(obj, name, value)` changes something for one test and puts it back afterwards.
- A change made by hand with `setattr` leaks into later tests.

## Commands

```bash
mkdir -p practice/day-13/01-measure-then-speed-up
python practice/day-13/01-measure-then-speed-up/example_d13_l01_01.py
python -m pytest -q --durations=8
python practice/day-13/01-measure-then-speed-up/example_d13_l01_02.py
python practice/day-13/01-measure-then-speed-up/autouse_bug.py
python practice/day-13/01-measure-then-speed-up/leak_bug.py
python practice/day-13/01-measure-then-speed-up/exercise_1_autouse.py
python -m pytest -q --durations=5
```

## Examples

### `example_d13_l01_01.py`: --durations: measure before you optimise

```python
# path: fastapi-in-14-days/practice/day-13/01-measure-then-speed-up/example_d13_l01_01.py
import time
import pytest

def test_slow():
    time.sleep(0.3)

def test_fast():
    assert True

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    # --durations=n lists the n slowest tests.
    flags += ["-W", "ignore", "--durations=2"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
============================= slowest 2 durations ==============================
0.30s call     practice/day-13/01-measure-then-speed-up/example_d13_l01_01.py::test_slow
(1 durations < 0.005s hidden.  Use -vv to show these durations.)
2 passed in 0.31s
exit code 0
```

test slow, at about three tenths of a second, at the top of slowest durations. Your numbers will differ slightly; the order won't.

### `example_d13_l01_02.py`: autouse + monkeypatch: cheap in tests, restored afterwards

```python
# path: fastapi-in-14-days/practice/day-13/01-measure-then-speed-up/example_d13_l01_02.py
import types
import pytest

# SimpleNamespace(a=1): an object with attribute a.
cfg = types.SimpleNamespace(hashing="strong")

@pytest.fixture(autouse=True)
def cheap_hashing(monkeypatch):
    """Use cheap hashing during each test."""
    # monkeypatch.setattr(obj, name, v): undone after.
    monkeypatch.setattr(cfg, "hashing", "cheap")

def test_one():
    assert cfg.hashing == "cheap"

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code, cfg.hashing)
```

Output:

```text
.                                                                        [100%]
1 passed in 0.01s
exit code 0 strong
```

Exit code zero, and strong. Inside the test it was cheap; afterwards monkeypatch put it back. The rule: production keeps the strong setting, only the tests use a cheap one.

## Workbase: what this lecture adds

### `tests/conftest.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import models
from app.activity import get_session_factory
from app.core import security
from app.core.database import (
    Base,
    enable_sqlite_foreign_keys,
    get_db,
)
from app.core.security import create_access_token
from app.main import app
from app.models.user import User

# autouse=True runs the fixture before every test:
@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Hash with cheap settings, for speed."""
    # Argon2 is slow on purpose; tests need no safety.
    cheap = PasswordHash((
        Argon2Hasher(
            time_cost=1,
            memory_cost=1024,
            parallelism=1,
        ),
    ))
    monkeypatch.setattr(
        security, "_password_hash", cheap
    )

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
    overrides[get_session_factory] = (
        lambda: TestingSession
    )
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def make_client(client, db):
    """A function that makes logged-in clients."""

    def _make(email, full_name="Test User"):
        """A client for a new user with email."""
        user = User(
            email=email,
            full_name=full_name,
            hashed_password="not-used",
        )
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
        return TestClient(
            app,
            headers={
                "Authorization": f"Bearer {token}"
            },
        )
    return _make

@pytest.fixture
def auth_client(make_client):
    """A client logged in as a test user."""
    return make_client(
        "tester@example.com", "Tester"
    )

@pytest.fixture
def workspace_id(auth_client):
    """The id of a workspace the user owns."""
    return auth_client.post(
        "/workspaces", json={"name": "Acme"}
    ).json()["id"]
```

## Validate

```bash
python -m pytest -q --durations=5
```

Expected:

```text
........................................................................ [ 92%]
......                                                                   [100%]
============================= slowest 5 durations ==============================
0.14s call     tests/test_activity.py::test_completing_twice_records_once
0.11s call     tests/test_login.py::test_unknown_email_gets_the_same_answer
0.09s setup    tests/test_task_queries.py::test_search_ignores_case
0.09s setup    tests/test_task_queries.py::test_filter_by_assignee
0.09s setup    tests/test_task_queries.py::test_filters_combine
78 passed in 4.09s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Autouse=True applies a fixture to every test | `exit code 1` | `@pytest.fixture` | `# path: fastapi-in-14-days/practice/day-13/01-measure-then-speed-up/autouse_bug.py`<br>`@pytest.fixture(autouse=True)` |
| Monkeypatch undoes its change; a change by hand leaks into later tests | `exit code 1` | `def test_a_cheap():`<br>`setattr(cfg, "hashing", "cheap")` | `# path: fastapi-in-14-days/practice/day-13/01-measure-then-speed-up/leak_bug.py`<br>`def test_a_cheap(monkeypatch):`<br>`monkeypatch.setattr(cfg, "hashing", "cheap")` |

## Exercise

**Quiet mode** (`exercise_1_autouse.py`)

- Given: settings with verbose = True
- Task: write an autouse fixture that sets verbose to False with monkeypatch, and two tests that check it; run them
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-13/01-measure-then-speed-up/exercise_1_autouse.py
import types
import pytest

settings = types.SimpleNamespace(verbose=True)

@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    """Turn verbose off for each test."""
    monkeypatch.setattr(
        settings, "verbose", False
    )

def test_one():
    assert settings.verbose is False

def test_two():
    assert settings.verbose is False

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why measure with durations before changing anything?**
   So you fix what's really slow, not what you guess.
2. **Why is it fine to weaken Argon2 in tests, but never in production?**
   Test passwords protect nothing. Real ones need the slow hash against attackers.
3. **What does autouse equals true do?**
   It applies the fixture to every test, without the test naming it.

## Try it

Comment out the monkeypatch line, run durations five again, and watch the password tests come back to the top. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
