# Day 13, Lecture 3: Closing the gaps, feature by feature

*FastAPI in 14 Days · Day 13 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Close the coverage gaps with tests for tokens, settings, roles, assignees, activity failures and the database helpers.

## Key ideas

- `with pytest.raises(ValueError, match=pattern):` passes only for that error with that message.
- `match` is a case-sensitive search in the message.
- A generator's cleanup runs only when it's closed: `generator.close()` runs its `finally`.
- Test each way a token can be wrong: malformed, expired, for a deleted user, signed with another key.
- A failed activity write must be logged, not raised.

## Commands

```bash
mkdir -p practice/day-13/03-closing-the-gaps
python practice/day-13/03-closing-the-gaps/example_d13_l03_01.py
python practice/day-13/03-closing-the-gaps/example_d13_l03_02.py
python practice/day-13/03-closing-the-gaps/match_bug.py
python practice/day-13/03-closing-the-gaps/close_bug.py
python practice/day-13/03-closing-the-gaps/exercise_1_raises.py
python -m pytest -q --cov=app --cov-report=term-missing
python -m pytest -q --cov=app --cov-report=term-missing | grep TOTAL
```

## Examples

### `example_d13_l03_01.py`: pytest.raises: a test that something fails

```python
# path: fastapi-in-14-days/practice/day-13/03-closing-the-gaps/example_d13_l03_01.py
import pytest

def test_bad_number():
    pattern = "invalid literal"
    # match=pattern searches the error's message:
    with pytest.raises(ValueError, match=pattern):
        int("abc")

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

One passed. If int didn't raise, or raised something else, the test would fail.

### `example_d13_l03_02.py`: close() runs a generator's finally block

```python
# path: fastapi-in-14-days/practice/day-13/03-closing-the-gaps/example_d13_l03_02.py
events = []

def get_db():
    """A session, closed when we're done."""
    events.append("open")

    try:
        yield "session"
    finally:
        events.append("closed")

generator = get_db()
print(next(generator), events)
generator.close()
print(events)
```

Output:

```text
session ['open']
['open', 'closed']
```

The session, with open, then open and closed. close is what FastAPI does after a request, so a test can do it too.

## Workbase: what this lecture adds

### `tests/test_tokens.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tokens.py
from datetime import datetime, timedelta, timezone
import jwt
from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
)

def _get_me(client, token):
    """Ask for /users/me with this token."""
    return client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

def test_malformed_token_is_rejected(client):
    assert (
        _get_me(client, "not-a-token").status_code
        == 401
    )

def test_expired_token_is_rejected(
    client, monkeypatch
):
    monkeypatch.setattr(
        settings,
        "access_token_expire_minutes",
        -5,
    )
    assert (
        _get_me(
            client, create_access_token(1)
        ).status_code
        == 401
    )

def test_token_for_a_deleted_user_is_rejected(
    client,
):
    assert (
        _get_me(
            client, create_access_token(999)
        ).status_code
        == 401
    )

def test_a_token_with_another_key_is_rejected(
    client, make_client
):
    # User 1 exists.
    make_client("ana@example.com", "Ana")
    expires = datetime.now(
        timezone.utc
    ) + timedelta(minutes=5)
    forged = jwt.encode(
        {"sub": "1", "exp": expires},
        "x" * 32,
        algorithm="HS256",
    )
    assert (
        _get_me(client, forged).status_code == 401
    )

def test_decoding_garbage_returns_none():
    assert decode_access_token("garbage") is None
```

### `tests/test_settings.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_settings.py
import pytest
from pydantic import ValidationError
from app.core.config import Settings

def test_placeholder_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(
            secret_key="change-me-" + "x" * 30
        )

def test_short_secret_key_is_refused():
    with pytest.raises(ValidationError):
        Settings(secret_key="too-short")
```

### `tests/test_workspace_roles.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_workspace_roles.py

def _me(client):
    """The id of the client's user."""
    return client.get("/users/me").json()["id"]

def _add(
    owner, workspace_id, email, role="member"
):
    """Have the owner add a member by email."""
    url = f"/workspaces/{workspace_id}/members"
    return owner.post(
        url, json={"email": email, "role": role}
    )

def test_removing_an_unknown_member_is_a_404(
    auth_client, workspace_id
):
    response = auth_client.delete(
        f"/workspaces/{workspace_id}/members/999"
    )
    assert response.status_code == 404
    assert (
        response.json()["error"]["message"]
        == "Member not found"
    )

def test_a_member_cannot_remove_members(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    _add(
        auth_client,
        workspace_id,
        "bob@example.com",
    )
    members = (
        f"/workspaces/{workspace_id}/members"
    )
    response = bob.delete(
        f"{members}/{_me(auth_client)}"
    )
    assert response.status_code == 403

def test_a_second_owner_lets_the_first_one_leave(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    _add(
        auth_client,
        workspace_id,
        "bob@example.com",
        role="owner",
    )
    members = (
        f"/workspaces/{workspace_id}/members"
    )
    response = auth_client.delete(
        f"{members}/{_me(auth_client)}"
    )
    assert response.status_code == 204
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).json()["role"]
        == "owner"
    )
```

### `tests/test_assignees.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_assignees.py

def _new_project(client, workspace_id):
    """Create a project there; give its id."""
    project = client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    )
    return project.json()["id"]

def test_creating_needs_a_member_assignee(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    project_id = _new_project(
        auth_client, workspace_id
    )
    task = {"title": "One", "assignee_id": bob_id}
    assert (
        auth_client.post(
            f"/projects/{project_id}/tasks",
            json=task,
        ).status_code
        == 422
    )

def test_creating_with_a_member_assignee(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    project_id = _new_project(
        auth_client, workspace_id
    )
    task = {"title": "One", "assignee_id": bob_id}
    response = auth_client.post(
        f"/projects/{project_id}/tasks", json=task
    )
    assert response.status_code == 201
    assert (
        response.json()["assignee_id"] == bob_id
    )
```

### `tests/test_activity_failures.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_activity_failures.py
import logging
from app.activity import write_activity

def test_a_failed_activity_write_is_logged(
    caplog,
):
    def broken_session_factory():
        """Fail as if the database were down."""
        raise RuntimeError("database is down")

    with caplog.at_level(
        logging.ERROR, logger="workbase.activity"
    ):
        # It must not raise.
        write_activity(
            broken_session_factory,
            1,
            1,
            "task.created",
            "x",
        )
    assert (
        "Could not record activity task.created"
        in caplog.text
    )
```

### `tests/test_database.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_database.py
from app.activity import get_session_factory
from app.core.database import SessionLocal, get_db

def test_get_db_yields_a_session_and_closes_it():
    generator = get_db()
    session = next(generator)
    assert session.is_active
    # close() runs the cleanup in the finally block.
    generator.close()

def test_the_default_factory_is_the_real_one():
    assert get_session_factory() is SessionLocal
```

### `tests/test_task_reading.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_task_reading.py

def test_a_task_can_be_read_by_id(
    auth_client, workspace_id
):
    project = auth_client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    )
    task = auth_client.post(
        f"/projects/{project.json()['id']}/tasks",
        json={"title": "One"},
    )
    response = auth_client.get(
        f"/tasks/{task.json()['id']}"
    )
    assert response.status_code == 200
    assert response.json()["title"] == "One"
```

## Validate

```bash
python -m pytest -q --cov=app --cov-report=term-missing
```

Expected:

```text
........................................................................ [ 76%]
......................                                                   [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.14.6-final-0 ________________

Name                         Stmts   Miss  Cover   Missing
----------------------------------------------------------
app/__init__.py                  0      0   100%
app/activity.py                 24      0   100%
app/core/__init__.py             0      0   100%
app/core/config.py              18      0   100%
app/core/cors.py                 6      0   100%
app/core/database.py            21      0   100%
app/core/errors.py              30      0   100%
app/core/logging_config.py      15      0   100%
app/core/security.py            22      0   100%
app/dependencies.py             52      0   100%
app/main.py                     23      0   100%
app/models/__init__.py           7      0   100%
app/models/activity_log.py      12      0   100%
app/models/comment.py           13      0   100%
app/models/membership.py        12      0   100%
app/models/project.py           15      0   100%
app/models/task.py              17      0   100%
app/models/user.py              12      0   100%
app/models/workspace.py         12      0   100%
app/pagination.py               17      0   100%
app/routers/__init__.py          0      0   100%
app/routers/activity.py         11      0   100%
app/routers/auth.py             29      0   100%
app/routers/comments.py         16      0   100%
app/routers/projects.py         34      0   100%
app/routers/tasks.py            50      0   100%
app/routers/users.py            15      0   100%
app/routers/workspaces.py       52      0   100%
app/schemas/__init__.py          0      0   100%
app/schemas/activity.py          5      0   100%
app/schemas/auth.py              3      0   100%
app/schemas/comment.py           6      0   100%
app/schemas/project.py          19      0   100%
app/schemas/task.py             30      0   100%
app/schemas/user.py             12      0   100%
app/schemas/workspace.py        16      0   100%
app/task_filters.py             33      0   100%
----------------------------------------------------------
TOTAL                          659      0   100%
94 passed in 4.43s
```

```bash
python -m pytest -q --cov=app --cov-report=term-missing | grep TOTAL
```

Expected:

```text
TOTAL                          659      0   100%
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Match is a case-sensitive search in the message | `exit code 1` | `pattern = "secret key"` | `# path: fastapi-in-14-days/practice/day-13/03-closing-the-gaps/match_bug.py`<br>`pattern = "SECRET_KEY"` |
| A generator's cleanup runs only when it's closed | `exit code 1` |  | `# path: fastapi-in-14-days/practice/day-13/03-closing-the-gaps/close_bug.py`<br>`generator.close()` |

## Exercise

**Division** (`exercise_1_raises.py`)

- Given: a function ratio(a, b)
- Task: write ratio, and a test that ratio(1, 0) raises ZeroDivisionError matching by zero; run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-13/03-closing-the-gaps/exercise_1_raises.py
import pytest

def ratio(a: int, b: int) -> float:
    """a divided by b."""
    return a / b

def test_zero():
    error = ZeroDivisionError

    with pytest.raises(error, match="by zero"):
        ratio(1, 0)

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which of these tests protects against a security hole?**
   The token signed with another key. Without it, a forged token's branch was never tested.
2. **Why does the get D B test call generator dot close?**
   To run the cleanup in its finally block, as FastAPI does.
3. **Does a hundred percent coverage mean the app has no bugs?**
   No. It means every line ran, not that every mistake was tested.

## Try it

In decode access token, change the algorithms list to include none as well. Do the tests notice? They won't, and that's the lesson: coverage shows lines that ran, not mistakes nobody tested. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
