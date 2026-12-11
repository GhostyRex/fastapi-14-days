# Day 13: Testing consolidation

**Today's working output:** a fast test suite, a coverage report you can read, and the gaps it reveals closed with new tests.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

You already have a large suite. Today is about whether you can **trust** it. We ask three questions:

1. Is it **fast** enough that you will run it all the time?
2. What does it **not** test?
3. Can you **run exactly the tests you need**, when you need them?

This is how your tests are organized, one file per feature:

| File | What it proves |
| --- | --- |
| `test_auth.py`, `test_login.py` | registration, passwords, login, tokens |
| `test_workspaces.py`, `test_permissions.py` | roles and who may do what |
| `test_projects.py`, `test_tasks.py`, `test_task_queries.py` | projects, tasks, filters, sorting, paging |
| `test_comments.py`, `test_activity.py` | comments and the activity log |
| `test_errors.py`, `test_logging_and_cors.py` | the error format, logging, CORS |

---

## Lecture 1: Measure first, then speed up (about 12 min)

A suite that takes minutes is a suite that nobody runs. But do not guess what is slow. **Measure.** pytest can show the slowest tests:

```bash
python -m pytest -q --durations=8
```

Look at the list under `slowest 8 durations`. On many machines the list is led by tests that register or log in a user. Whatever your list shows, fix the top of it first. That is not a bug: Argon2 is **slow on purpose**, so an attacker cannot guess passwords quickly (Day 7). But in tests, hashing a throwaway password at full strength 30 times is just waiting.

The fix has a strict rule: **production keeps the strong setting. Only the tests use a cheap one.** An automatic fixture swaps the hasher for every test. The hashes it makes are still real Argon2id hashes, only with lower costs:

Replace `tests/conftest.py`:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.activity import get_session_factory
from app.core import security
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Argon2 is slow on purpose. In tests we use cheap settings so the suite stays fast."""
    cheap = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),))
    monkeypatch.setattr(security, "_password_hash", cheap)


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
    app.dependency_overrides[get_session_factory] = lambda: TestingSession
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_client(client, db):
    """Returns a function that creates a user and a client logged in as that user."""

    def _make(email, full_name="Test User"):
        user = User(email=email, full_name=full_name, hashed_password="not-used")
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def auth_client(make_client):
    return make_client("tester@example.com", "Tester")


@pytest.fixture
def workspace_id(auth_client):
    return auth_client.post("/workspaces", json={"name": "Acme"}).json()["id"]
```

**Validate**
```bash
python -m pytest -q --durations=5
```
Expected: a final line starting with `78 passed`, and the tests that register or log in users no longer lead the `slowest` list. On a normal laptop the whole run takes a few seconds. If yours takes far longer, something else is probably using your computer's CPU, and that is worth finding out.

**Recap**
1. Why measure with `--durations` before changing anything?
2. Why is it acceptable to weaken Argon2 in tests but never in production?
3. What does `autouse=True` do?

**Try it:** comment out the `monkeypatch.setattr` line, run `--durations=5` again, and watch the password tests come back to the top. Then undo.

---

## Lecture 2: Reading a coverage report (about 12 min)

**Coverage** shows which lines of your code ran while the tests ran. It cannot tell you your tests are *good*. It can tell you, reliably, what is **definitely untested**. That is where bugs hide.

Add the plugin. Replace `requirements.txt` and install:

<!-- file: requirements.txt -->
```
fastapi==0.166.0
uvicorn[standard]==0.56.0
pydantic-settings==2.16.4
pytest==9.2.0
httpx==0.29.0
sqlalchemy==2.1.10
alembic==1.20.1
pwdlib[argon2]==0.4.2
email-validator==2.4.0
pyjwt==2.15.1
python-multipart==0.0.34
pytest-cov==7.1.0
```

```bash
pip install -r requirements.txt
```

Replace `.gitignore` so the HTML report is never committed:

<!-- file: .gitignore -->
```
.venv/
__pycache__/
*.pyc
.pytest_cache/
.env
*.db
*.sqlite3
.coverage
htmlcov/
```

Run the report:

```bash
python -m pytest -q --cov=app --cov-report=term-missing
```

You get a table with one row per file:

- `Stmts`: how many executable lines the file has
- `Miss`: how many never ran
- `Cover`: the percentage
- `Missing`: the **line numbers** that never ran. This column is the useful one.

Your `TOTAL` should be around 98%. That looks great. **Look at the Missing column anyway.** Open each file at those lines and ask: *what would happen if that line were wrong?* You will find lines like these:

- the branch that rejects a bad or forged **token** (a security branch!)
- what happens when **recording activity fails**
- what a **bad secret key** does at startup
- the **success** path of `GET /tasks/{id}`: we tested the 404, but never a task that exists

High coverage hid important gaps. Always read the lines, not just the number.

For a browsable version, run `python -m pytest -q --cov=app --cov-report=html` and open `htmlcov/index.html`. Missed lines are shown in red.

**Validate**
```bash
python -m pytest -q --cov=app --cov-report=term-missing
```
Expected: a table ending in a `TOTAL` row above `95%`, and a `Missing` column with line numbers in `security.py`, `activity.py`, `config.py` and a few others.

**Recap**
1. What does 100% line coverage not tell you?
2. Why is the `Missing` column more useful than the percentage?
3. Why is an untested security branch worse than an untested log line?

**Try it:** run the HTML report and click `app/core/security.py`.

---

## Lecture 3: Closing the gaps, feature by feature (about 20 min)

Every new test below targets something the coverage report showed, and goes in the file for its feature.

Create `tests/test_tokens.py`. A token can be wrong in four different ways, and each one must give a 401:

<!-- file: tests/test_tokens.py -->
```python
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.core.security import create_access_token, decode_access_token


def _get_me(client, token):
    return client.get("/users/me", headers={"Authorization": f"Bearer {token}"})


def test_malformed_token_is_rejected(client):
    assert _get_me(client, "not-a-token").status_code == 401


def test_expired_token_is_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "access_token_expire_minutes", -5)
    assert _get_me(client, create_access_token(1)).status_code == 401


def test_token_for_a_deleted_user_is_rejected(client):
    assert _get_me(client, create_access_token(999)).status_code == 401


def test_token_signed_with_another_key_is_rejected(client, make_client):
    make_client("ana@example.com", "Ana")  # user 1 exists
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    forged = jwt.encode({"sub": "1", "exp": expires}, "x" * 32, algorithm="HS256")
    assert _get_me(client, forged).status_code == 401


def test_decoding_garbage_returns_none():
    assert decode_access_token("garbage") is None
```

Create `tests/test_settings.py`. A bad key must stop the app, so it is worth a test:

<!-- file: tests/test_settings.py -->
```python
import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_placeholder_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(secret_key="change-me-" + "x" * 30)


def test_short_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(secret_key="too-short")
```

Create `tests/test_workspace_roles.py`. These are the corners of rules 4 and 7:

<!-- file: tests/test_workspace_roles.py -->
```python
def _me(client):
    return client.get("/users/me").json()["id"]


def _add(owner, workspace_id, email, role="member"):
    url = f"/workspaces/{workspace_id}/members"
    return owner.post(url, json={"email": email, "role": role})


def test_removing_an_unknown_member_is_a_404(auth_client, workspace_id):
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/999")
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Member not found"


def test_a_member_cannot_remove_members(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add(auth_client, workspace_id, "bob@example.com")
    response = bob.delete(f"/workspaces/{workspace_id}/members/{_me(auth_client)}")
    assert response.status_code == 403


def test_a_second_owner_lets_the_first_one_leave(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add(auth_client, workspace_id, "bob@example.com", role="owner")
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/{_me(auth_client)}")
    assert response.status_code == 204
    assert bob.get(f"/workspaces/{workspace_id}").json()["role"] == "owner"
```

Create `tests/test_assignees.py`. Day 9 tested the rule on update. Creation has the same rule:

<!-- file: tests/test_assignees.py -->
```python
def _new_project(client, workspace_id):
    project = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    return project.json()["id"]


def test_assignee_must_be_a_member_when_creating_a_task(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    project_id = _new_project(auth_client, workspace_id)
    task = {"title": "One", "assignee_id": bob_id}
    assert auth_client.post(f"/projects/{project_id}/tasks", json=task).status_code == 422


def test_a_member_can_be_assigned_when_creating_a_task(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    project_id = _new_project(auth_client, workspace_id)
    task = {"title": "One", "assignee_id": bob_id}
    response = auth_client.post(f"/projects/{project_id}/tasks", json=task)
    assert response.status_code == 201
    assert response.json()["assignee_id"] == bob_id
```

Create `tests/test_activity_failures.py`. Background code must never take anything down, so we prove it:

<!-- file: tests/test_activity_failures.py -->
```python
import logging

from app.activity import write_activity


def test_a_failed_activity_write_is_swallowed_and_logged(caplog):
    def broken_session_factory():
        raise RuntimeError("database is down")

    with caplog.at_level(logging.ERROR, logger="workbase.activity"):
        write_activity(broken_session_factory, 1, 1, "task.created", "x")  # must not raise
    assert "Could not record activity task.created" in caplog.text
```

Create `tests/test_database.py`. Tests always replace these two pieces, so nothing else ever exercises them:

<!-- file: tests/test_database.py -->
```python
from app.activity import get_session_factory
from app.core.database import SessionLocal, get_db


def test_get_db_yields_a_session_and_closes_it():
    generator = get_db()
    session = next(generator)
    assert session.is_active
    generator.close()  # runs the cleanup code in the finally block


def test_the_default_session_factory_is_the_real_one():
    assert get_session_factory() is SessionLocal
```

Create `tests/test_task_reading.py`. The coverage report showed that reading a task that exists was never tested, only the case where it does not:

<!-- file: tests/test_task_reading.py -->
```python
def test_a_task_can_be_read_by_id(auth_client, workspace_id):
    project = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    task = auth_client.post(f"/projects/{project.json()['id']}/tasks", json={"title": "One"})
    response = auth_client.get(f"/tasks/{task.json()['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "One"
```

**Validate**
```bash
python -m pytest -q --cov=app --cov-report=term-missing
```
Expected: a final line starting with `94 passed`, and a `TOTAL` row at `100%`.

**Recap**
1. Which of these tests protects against a security hole?
2. Why does `test_get_db_yields_a_session_and_closes_it` call `generator.close()`?
3. Does 100% coverage mean the app has no bugs?

**Try it:** in `decode_access_token`, change `algorithms=[ALGORITHM]` to `algorithms=["HS256", "none"]`. Do the tests notice? (They should not, and that is the lesson: coverage shows lines that ran, not mistakes that were never tested.) Then undo.

---

## Lecture 4: Running the tests you need (about 10 min)

Running everything is for before you commit. While you work, you run *less*. These are the flags worth knowing:

| Command | What it does |
| --- | --- |
| `python -m pytest tests/test_tokens.py` | one file |
| `python -m pytest tests/test_tokens.py::test_expired_token_is_rejected` | one test |
| `python -m pytest -k expired` | every test whose name contains `expired` |
| `python -m pytest -x` | stop at the first failure |
| `python -m pytest --lf` | run only the tests that failed last time |
| `python -m pytest -v` | one line per test, with its name |
| `python -m pytest --durations=5` | the five slowest tests |

**Validate**
```bash
python -m pytest tests/test_tokens.py -q
python -m pytest -q -k expired
python -m pytest -q --cov=app --cov-fail-under=100 > /dev/null; echo "exit code: $?"
```
Expected: `5 passed`; then `1 passed, 93 deselected`; then `exit code: 0`. The last command fails the run, with a non-zero exit code, if coverage ever drops below 100%. That is how teams stop coverage from sliding.

**Recap**
1. Which flag would you use to rerun only what just broke?
2. When would you run the whole suite?

**Try it:** break a test on purpose, run `python -m pytest -x`, fix it, and run `python -m pytest --lf`.

---

## Daily exercise

Create a fixture `bob` in `tests/conftest.py`: a client logged in as a second user who is already a **member** of `workspace_id`. Then rewrite `test_member_cannot_delete_a_project` in `tests/test_permissions.py` to use it, and check the suite still passes.

## Daily challenge

Write `tests/test_permission_matrix.py`: one **parametrized** test that tries to delete a project as an owner, a member and an outsider, and expects `204`, `403` and `404`. (Hint: `@pytest.mark.parametrize("who, expected", [...])`.)

## Done when

- `python -m pytest` passes in seconds, not minutes, with far more than 25 tests
- Tests cover authentication, tasks, comments and permissions
- You can read a coverage report and name what was missing
- Your work is committed. Run `scripts/student-finish-day.sh 13`.
