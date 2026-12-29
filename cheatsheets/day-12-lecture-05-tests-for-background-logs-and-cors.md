# Day 12, Lecture 5: Tests for background work, logs and CORS

*FastAPI in 14 Days · Day 12 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test background writes, log lines and CORS answers.

## Key ideas

- `caplog` captures log records: assert on what was logged.
- Capture at the level of the line you test: `caplog.at_level(logging.INFO)`.
- `record.getMessage()` fills in the arguments; `record.msg` is only the template.
- TestClient runs background tasks before it returns, so their effects can be checked at once.
- A preflight from a stranger gets no allow header.

## Commands

```bash
mkdir -p practice/day-12/05-tests-for-background-logs-and-cors
python practice/day-12/05-tests-for-background-logs-and-cors/example_d12_l05_01.py
python practice/day-12/05-tests-for-background-logs-and-cors/level_bug.py
python practice/day-12/05-tests-for-background-logs-and-cors/message_bug.py
python practice/day-12/05-tests-for-background-logs-and-cors/exercise_1_caplog.py
python -m pytest -q
```

## Examples

### `example_d12_l05_01.py`: caplog: assert on what was logged

```python
# path: fastapi-in-14-days/practice/day-12/05-tests-for-background-logs-and-cors/example_d12_l05_01.py
import logging
import pytest

def test_logs(caplog):
    shop = logging.getLogger("shop")
    # caplog.at_level(n, name) captures name's lines at n:
    with caplog.at_level(logging.INFO, "shop"):
        shop.info("sold %s", "apples")
    # record.getMessage(): the line, arguments filled in.
    record = caplog.records[0]
    assert record.getMessage() == "sold apples"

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

One passed. at level makes sure info lines from that logger are captured, whatever the configuration.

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
from app.activity import get_session_factory
from app.core.database import (
    Base,
    enable_sqlite_foreign_keys,
    get_db,
)
from app.core.security import create_access_token
from app.main import app
from app.models.user import User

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

### `tests/test_activity.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_activity.py

def _make_task(client, workspace_id):
    """Create a project and task; give its id."""
    project = client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    )
    project_id = project.json()["id"]
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    ).json()["id"]

def _actions(client, workspace_id, query=""):
    """The (action, detail) pairs on a page."""
    url = f"/workspaces/{workspace_id}/activity"
    response = client.get(url + query)
    return [
        (item["action"], item["detail"])

        for item in response.json()["items"]
    ]

def test_creating_a_task_records_activity(
    auth_client, workspace_id
):
    _make_task(auth_client, workspace_id)
    assert _actions(
        auth_client, workspace_id
    ) == [("task.created", "Write spec")]

def test_completing_a_task_records_activity(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "done"},
    )
    assert _actions(
        auth_client, workspace_id
    ) == [
        ("task.completed", "Write spec"),
        ("task.created", "Write spec"),
    ]

def test_other_status_changes_are_not_recorded(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert _actions(
        auth_client, workspace_id
    ) == [("task.created", "Write spec")]

def test_completing_twice_records_once(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "done"},
    )
    auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "done"},
    )
    completed = [
        a

        for a in _actions(
            auth_client, workspace_id
        )

        if a[0] == "task.completed"
    ]
    assert len(completed) == 1

def test_activity_is_paged(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "done"},
    )
    url = f"/workspaces/{workspace_id}/activity"
    page = auth_client.get(
        f"{url}?limit=1"
    ).json()
    assert (
        page["total"],
        len(page["items"]),
    ) == (2, 1)

def test_outsider_cannot_read_activity(
    make_client, workspace_id
):
    carol = make_client(
        "carol@example.com", "Carol"
    )
    assert (
        carol.get(
            f"/workspaces/{workspace_id}/activity"
        ).status_code
        == 404
    )
```

### `tests/test_logging_and_cors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_logging_and_cors.py
import logging
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.cors import add_cors

def test_requests_are_logged(client, caplog):
    with caplog.at_level(
        logging.INFO, logger="workbase.requests"
    ):
        client.get("/health")
    assert any(
        "GET /health -> 200"
        in record.getMessage()

        for record in caplog.records
    )

def _cors_client(origins):
    """A test app that allows these origins."""
    app = FastAPI()
    add_cors(app, origins)

    @app.get("/ping")
    def ping():
        """Answer ok."""
        return {"ok": True}
    return TestClient(app)

def test_cors_allows_a_configured_origin():
    client = _cors_client(
        ["http://localhost:3000"]
    )
    response = client.get(
        "/ping",
        headers={
            "Origin": "http://localhost:3000"
        },
    )
    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == "http://localhost:3000"
    )

def test_cors_ignores_other_origins():
    client = _cors_client(
        ["http://localhost:3000"]
    )
    response = client.get(
        "/ping",
        headers={"Origin": "http://evil.example"},
    )
    assert (
        "access-control-allow-origin"
        not in response.headers
    )

def test_cors_is_off_without_configured_origins():
    response = _cors_client([]).get(
        "/ping",
        headers={
            "Origin": "http://localhost:3000"
        },
    )
    assert (
        "access-control-allow-origin"
        not in response.headers
    )
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
........................................................................ [ 92%]
......                                                                   [100%]
78 passed in 5.68s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Capture at the level of the line you test | `exit code 1` | `with caplog.at_level(logging.WARNING, "shop"):` | `# path: fastapi-in-14-days/practice/day-12/05-tests-for-background-logs-and-cors/level_bug.py`<br>`with caplog.at_level(logging.INFO, "shop"):` |
| GetMessage() fills in the arguments; msg is the template | `exit code 1` | `assert record.msg == "sold apples"` | `# path: fastapi-in-14-days/practice/day-12/05-tests-for-background-logs-and-cors/message_bug.py`<br>`assert record.getMessage() == "sold apples"` |

## Exercise

**Low stock** (`exercise_1_caplog.py`)

- Given: a function that warns when stock is low
- Task: write check_stock, which logs the warning Low stock: %s, and a caplog test for apples; run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-12/05-tests-for-background-logs-and-cors/exercise_1_caplog.py
import logging
import pytest

def check_stock(item: str, count: int) -> None:
    """Warn when there are few left."""

    if count < 3:
        shop = logging.getLogger("shop")
        shop.warning("Low stock: %s", item)

def test_low_stock(caplog):
    with caplog.at_level(logging.WARNING, "shop"):
        check_stock("apples", 1)
    records = caplog.records
    lines = [r.getMessage() for r in records]
    assert lines == ["Low stock: apples"]

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why must the tests replace get session factory?**
   Otherwise background writes would go to the real workbase dot D B, not the test database.
2. **Which test would fail if someone changed the default of cors origins to allow every origin?**
   CORS is off without configured origins, and other origins are ignored.

## Try it

In ActivityRecorder record, comment out the add task call, run the tests, and see which tests notice. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
