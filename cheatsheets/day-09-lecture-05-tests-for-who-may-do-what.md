# Day 9, Lecture 5: Tests for who may do what

*FastAPI in 14 Days · Day 9 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test the permissions for each role, with a factory fixture that makes as many logged-in users as a test needs.

## Key ideas

- A factory fixture returns a function: `make_client(email, name)`.
- Return the function, without calling it: `return _make`, not `return _make()`.
- Every test user needs an email of its own.
- Test each role: owner, member, outsider, and the expected 200, 403 or 404.
- Descriptive test names (`test_outsider_cannot_create_projects`) say what is being proved.

## Commands

```bash
mkdir -p practice/day-09/05-tests-for-who-may-do-what
python practice/day-09/05-tests-for-who-may-do-what/example_d09_l05_01.py
python practice/day-09/05-tests-for-who-may-do-what/factory_bug.py
python practice/day-09/05-tests-for-who-may-do-what/email_bug.py
python practice/day-09/05-tests-for-who-may-do-what/exercise_1_make_note.py
python -m pytest -q
```

## Examples

### `example_d09_l05_01.py`: a factory fixture returns a function

```python
# path: fastapi-in-14-days/practice/day-09/05-tests-for-who-may-do-what/example_d09_l05_01.py
import pytest

@pytest.fixture
def make_user():
    """A function that makes users."""

    def _make(name):
        """A user called name."""
        return name.title()
    return _make

def test_two_users(make_user):
    assert make_user("ana") == "Ana"
    assert make_user("bob") == "Bob"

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

One passed. The fixture returns the function itself, not a user, so the test can make as many users as it needs.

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

### `tests/test_login.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_login.py
REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}
LOGIN = {
    "username": "ana@example.com",
    "password": "s3cret-pass",
}

def _token(client):
    """Register Ana, log in, give the token."""
    client.post(
        "/auth/register", json=REGISTRATION
    )
    return client.post(
        "/auth/login", data=LOGIN
    ).json()["access_token"]

def test_login_returns_a_bearer_token(client):
    client.post(
        "/auth/register", json=REGISTRATION
    )
    response = client.post(
        "/auth/login", data=LOGIN
    )
    assert response.status_code == 200
    assert (
        response.json()["token_type"] == "bearer"
    )
    assert response.json()["access_token"]

def test_wrong_password_is_rejected(client):
    client.post(
        "/auth/register", json=REGISTRATION
    )
    response = client.post(
        "/auth/login",
        data={**LOGIN, "password": "wrong-pass"},
    )
    assert response.status_code == 401
    assert (
        response.json()["detail"]
        == "Incorrect email or password"
    )

def test_unknown_email_gets_the_same_answer(
    client,
):
    response = client.post(
        "/auth/login",
        data={
            **LOGIN,
            "username": "nobody@example.com",
        },
    )
    assert response.status_code == 401
    assert (
        response.json()["detail"]
        == "Incorrect email or password"
    )

def test_token_opens_the_me_endpoint(client):
    token = _token(client)
    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )
    assert response.status_code == 200
    assert (
        response.json()["email"]
        == "ana@example.com"
    )

def test_protected_routes_require_a_token(client):
    assert (
        client.get("/workspaces").status_code
        == 401
    )
    assert (
        client.post(
            "/workspaces", json={"name": "Acme"}
        ).status_code
        == 401
    )
    assert (
        client.get("/projects/1").status_code
        == 401
    )
    assert (
        client.get("/tasks/1").status_code == 401
    )
    assert (
        client.get("/users/me").status_code == 401
    )

def test_public_routes_stay_public(client):
    assert (
        client.get("/health").status_code == 200
    )
    assert (
        client.post(
            "/auth/register", json=REGISTRATION
        ).status_code
        == 201
    )

def test_patch_me_updates_only_the_name(
    auth_client,
):
    response = auth_client.patch(
        "/users/me",
        json={"full_name": "New Name"},
    )
    assert response.status_code == 200
    assert (
        response.json()["full_name"] == "New Name"
    )
    assert (
        response.json()["email"]
        == "tester@example.com"
    )
```

### `tests/test_projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_projects.py

def _projects_url(workspace_id):
    """The projects path of a workspace."""
    return f"/workspaces/{workspace_id}/projects"

def test_create_project(
    auth_client, workspace_id
):
    response = auth_client.post(
        _projects_url(workspace_id),
        json={"name": "Alpha"},
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }

def test_response_hides_internal_fields(
    auth_client, workspace_id
):
    response = auth_client.post(
        _projects_url(workspace_id),
        json={"name": "Alpha"},
    )
    assert "internal_note" not in response.json()

def test_short_name_is_rejected(
    auth_client, workspace_id
):
    response = auth_client.post(
        _projects_url(workspace_id),
        json={"name": "ab"},
    )
    assert response.status_code == 422

def test_missing_project_returns_404(auth_client):
    assert (
        auth_client.get(
            "/projects/999"
        ).status_code
        == 404
    )

def test_null_name_is_rejected_on_patch(
    auth_client, workspace_id
):
    project_id = auth_client.post(
        _projects_url(workspace_id),
        json={"name": "Alpha"},
    ).json()["id"]
    response = auth_client.patch(
        f"/projects/{project_id}",
        json={"name": None},
    )
    assert response.status_code == 422

def test_list_projects_of_a_workspace(
    auth_client, workspace_id
):
    auth_client.post(
        _projects_url(workspace_id),
        json={"name": "Alpha"},
    )
    auth_client.post(
        _projects_url(workspace_id),
        json={"name": "Bravo"},
    )
    response = auth_client.get(
        _projects_url(workspace_id)
    )
    assert [
        project["name"]

        for project in response.json()
    ] == ["Alpha", "Bravo"]
```

### `tests/test_tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tasks.py
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.task import Task

def _make_project(
    client, workspace_id, name="Alpha"
):
    """Create a project; give its id."""
    return client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": name},
    ).json()["id"]

def _make_task(
    client, workspace_id, title="Write spec"
):

    """Create a task; give its id."""
    project_id = _make_project(
        client, workspace_id
    )
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": title},
    ).json()["id"]

def test_created_task_appears_nested_in_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    response = auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert response.status_code == 201
    project = auth_client.get(
        f"/projects/{project_id}"
    ).json()
    assert [
        task["title"] for task in project["tasks"]
    ] == ["Write spec"]

def test_task_for_missing_project_returns_404(
    auth_client,
):
    response = auth_client.post(
        "/projects/999/tasks",
        json={"title": "Orphan"},
    )
    assert response.status_code == 404

def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))

    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_project_deletes_its_tasks(
    auth_client, db, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert (
        auth_client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Task)).all() == []

def test_list_tasks_for_a_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Two"},
    )
    response = auth_client.get(
        f"/projects/{project_id}/tasks"
    )
    assert [
        task["title"] for task in response.json()
    ] == ["One", "Two"]

def test_update_changes_only_the_sent_fields(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert response.status_code == 200
    assert (
        response.json()["status"] == "in_progress"
    )
    assert (
        response.json()["title"] == "Write spec"
    )

def test_invalid_status_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "finished"},
    )
    assert response.status_code == 422

def test_null_title_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}", json={"title": None}
    )
    assert response.status_code == 422

def test_unknown_assignee_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": 999},
    )
    assert response.status_code == 422
    assert (
        response.json()["detail"]
        == "Assignee must be a member of the"
        " workspace"
    )

def test_a_member_can_be_assigned(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": bob_id},
    )
    assert response.status_code == 200
    assert (
        response.json()["assignee_id"] == bob_id
    )

def test_missing_task_returns_404(auth_client):
    assert (
        auth_client.get("/tasks/999").status_code
        == 404
    )

def test_delete_task(auth_client, workspace_id):
    task_id = _make_task(
        auth_client, workspace_id
    )
    assert (
        auth_client.delete(
            f"/tasks/{task_id}"
        ).status_code
        == 204
    )
    assert (
        auth_client.get(
            f"/tasks/{task_id}"
        ).status_code
        == 404
    )
```

### `tests/test_workspaces.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_workspaces.py

def _me(client):
    """The id of the client's user."""
    return client.get("/users/me").json()["id"]

def test_creator_becomes_the_first_owner(
    auth_client,
):
    response = auth_client.post(
        "/workspaces", json={"name": "Acme"}
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Acme",
        "role": "owner",
    }
    members = auth_client.get(
        "/workspaces/1"
    ).json()["members"]
    assert [
        (m["user_id"], m["role"]) for m in members
    ] == [(_me(auth_client), "owner")]

def test_list_shows_only_my_workspaces(
    auth_client, make_client
):
    auth_client.post(
        "/workspaces", json={"name": "Acme"}
    )
    bob = make_client("bob@example.com", "Bob")
    assert bob.get("/workspaces").json() == []
    assert (
        len(auth_client.get("/workspaces").json())
        == 1
    )

def test_someone_elses_workspace_is_a_404(
    make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 404
    )

def test_owner_can_add_a_member(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    response = auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    assert response.status_code == 201
    assert response.json()["role"] == "member"
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 200
    )

def test_member_cannot_add_members(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    make_client("carol@example.com", "Carol")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    response = bob.post(
        url, json={"email": "carol@example.com"}
    )
    assert response.status_code == 403

def test_unknown_user_cannot_be_added(
    auth_client, workspace_id
):
    url = f"/workspaces/{workspace_id}/members"
    assert (
        auth_client.post(
            url,
            json={"email": "nobody@example.com"},
        ).status_code
        == 404
    )

def test_adding_a_member_twice_is_a_conflict(
    auth_client, make_client, workspace_id
):
    make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    assert (
        auth_client.post(
            url, json={"email": "bob@example.com"}
        ).status_code
        == 201
    )
    assert (
        auth_client.post(
            url, json={"email": "bob@example.com"}
        ).status_code
        == 409
    )

def test_last_owner_cannot_be_removed(
    auth_client, workspace_id
):
    members = (
        f"/workspaces/{workspace_id}/members"
    )
    url = f"{members}/{_me(auth_client)}"
    response = auth_client.delete(url)
    assert response.status_code == 409
    assert (
        response.json()["detail"]
        == "A workspace needs at least one owner"
    )

def test_owner_can_remove_a_member(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    response = auth_client.delete(
        f"{url}/{_me(bob)}"
    )
    assert response.status_code == 204
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 404
    )

def test_outsider_cannot_create_projects(
    make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    response = bob.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Intruder"},
    )
    assert response.status_code == 404
```

### `tests/test_permissions.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_permissions.py

def _me(client):
    """The id of the client's user."""
    return client.get("/users/me").json()["id"]

def _add_member(owner, workspace_id, email):
    """Have the owner add a member by email."""
    return owner.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": email},
    )

def _make_project(client, workspace_id):
    """Create a project there; give its id."""
    return client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    ).json()["id"]

def test_member_can_edit_projects_and_tasks(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    _add_member(
        auth_client,
        workspace_id,
        "bob@example.com",
    )
    response = bob.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    )
    assert response.status_code == 201
    project_id = response.json()["id"]
    assert (
        bob.patch(
            f"/projects/{project_id}",
            json={"description": "By Bob"},
        ).status_code
        == 200
    )
    assert (
        bob.post(
            f"/projects/{project_id}/tasks",
            json={"title": "One"},
        ).status_code
        == 201
    )

def test_member_cannot_delete_a_project(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    _add_member(
        auth_client,
        workspace_id,
        "bob@example.com",
    )
    project_id = _make_project(
        auth_client, workspace_id
    )
    assert (
        bob.delete(
            f"/projects/{project_id}"
        ).status_code
        == 403
    )
    assert (
        auth_client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )

def test_outsider_cannot_see_projects_or_tasks(
    auth_client, make_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    task_id = auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    ).json()["id"]
    carol = make_client(
        "carol@example.com", "Carol"
    )

    for url in (
        f"/projects/{project_id}",
        f"/projects/{project_id}/tasks",
        f"/tasks/{task_id}",
    ):
        assert carol.get(url).status_code == 404

def test_assignee_must_be_a_workspace_member(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    project_id = _make_project(
        auth_client, workspace_id
    )
    task_id = auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    ).json()["id"]
    assert (
        auth_client.patch(
            f"/tasks/{task_id}",
            json={"assignee_id": _me(bob)},
        ).status_code
        == 422
    )
    _add_member(
        auth_client,
        workspace_id,
        "bob@example.com",
    )
    assert (
        auth_client.patch(
            f"/tasks/{task_id}",
            json={"assignee_id": _me(bob)},
        ).status_code
        == 200
    )
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
............................................                             [100%]
44 passed in 2.94s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A factory fixture returns the function, without calling it | `exit code 1` | `return _make()` | `# path: fastapi-in-14-days/practice/day-09/05-tests-for-who-may-do-what/factory_bug.py`<br>`return _make` |
| Every test user needs an email of its own | `exit code 1` | `bob = make_client("tester@example.com")` | `# path: fastapi-in-14-days/practice/day-09/05-tests-for-who-may-do-what/email_bug.py`<br>`bob = make_client("bob@example.com")` |

## Exercise

**Numbered notes** (`exercise_1_make_note.py`)

- Given: nothing yet
- Task: write a make_note factory fixture that numbers notes from 1, and a test that two notes get 1 and 2; run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-09/05-tests-for-who-may-do-what/exercise_1_make_note.py
import pytest

@pytest.fixture
def make_note():
    """A function that numbers notes."""
    made = []

    def _make(text):
        """Keep the note; give its number."""
        made.append(text)
        return len(made)
    return _make

def test_numbering(make_note):
    assert make_note("one") == 1
    assert make_note("two") == 2

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which test fails if someone removes the membership check from get project or four oh four?**
   Outsider cannot see projects or tasks: Carol would get two hundred.
2. **Why do these tests need two users, when the Day 3 tests needed none?**
   Authorization is about the wrong user. You can only test that with a second one.
3. **What do the tests say about four oh three versus four oh four?**
   Four oh three for members without the permission, four oh four for outsiders.

## Try it

In get membership, change the four oh four to a four oh three, run the tests, and see how many notice. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
