# Day 8, Lecture 5: Tests with a logged-in user

*FastAPI in 14 Days · Day 8 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Give the tests a logged-in client, built on the anonymous one.

## Key ideas

- An `auth_client` fixture registers a user, logs in, and sets the `Authorization` header.
- A fixture gives the test what it returns.
- A test that something is refused needs the anonymous `client`, not `auth_client`.
- `re.search(r"\bpassword\b", text)`: `\b` matches whole words only.
- Every protected route without a token is a 401.

## Commands

```bash
mkdir -p practice/day-08/05-tests-with-a-logged-in-user
python practice/day-08/05-tests-with-a-logged-in-user/example_d08_l05_01.py
python practice/day-08/05-tests-with-a-logged-in-user/example_d08_l05_02.py
sed -i -E 's/\bclient\b/auth_client/g' tests/test_projects.py tests/test_tasks.py
python -m pytest -q tests/test_projects.py tests/test_tasks.py
python practice/day-08/05-tests-with-a-logged-in-user/return_fixture_bug.py
python practice/day-08/05-tests-with-a-logged-in-user/fixture_choice_bug.py
python practice/day-08/05-tests-with-a-logged-in-user/exercise_1_admin_client.py
python -m pytest -q
```

## Examples

### `example_d08_l05_01.py`: a logged-in client fixture, built on the anonymous one

```python
# path: fastapi-in-14-days/practice/day-08/05-tests-with-a-logged-in-user/example_d08_l05_01.py
from typing import Annotated
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient

app = FastAPI()

# Header() reads the request header of that name.
Auth = Annotated[str, Header()]

@app.get("/who")
def who(authorization: Auth = "nobody") -> dict:
    """Give back the Authorization header."""
    return {"authorization": authorization}

@pytest.fixture
def client():
    """A client that sends no token."""
    return TestClient(app)

@pytest.fixture
def auth_client(client):
    """A client that sends a token."""
    # TestClient(app, headers=h) sends h every time.
    headers = {"Authorization": "Bearer abc"}
    return TestClient(app, headers=headers)

def test_anonymous(client):
    answer = client.get("/who").json()
    assert answer == {"authorization": "nobody"}

def test_logged_in(auth_client):
    answer = auth_client.get("/who").json()
    expected = {"authorization": "Bearer abc"}
    assert answer == expected

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
2 passed in 0.02s
exit code 0
```

Two passed. Asking for client in auth client means the database override is in place first. Workbase's auth client makes a user directly, and a token with our own function, which skips the slow password hash.

### `example_d08_l05_02.py`: \b matches whole words only

```python
# path: fastapi-in-14-days/practice/day-08/05-tests-with-a-logged-in-user/example_d08_l05_02.py
import re

line = "def test(client): client.get(TestClient)"

# re.sub(pattern, new, text) replaces every match.
print(re.sub(r"\bclient\b", "auth_client", line))
```

Output:

```text
def test(auth_client): auth_client.get(TestClient)
```

Both clients renamed, and TestClient untouched. Backslash b is a word boundary, so it only matches client as a whole word. sed uses the same pattern.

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
def auth_client(client, db):
    """A client logged in as a test user."""
    user = User(
        email="tester@example.com",
        full_name="Tester",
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
        client.get("/projects").status_code == 401
    )
    assert (
        client.post(
            "/projects", json={"name": "Alpha"}
        ).status_code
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

## Validate

```bash
python -m pytest -q
```

Expected:

```text
.............................                                            [100%]
29 passed in 2.12s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A fixture gives the test what it returns | `exit code 1` | `TestClient(app, headers=headers)` | `# path: fastapi-in-14-days/practice/day-08/05-tests-with-a-logged-in-user/return_fixture_bug.py`<br>`return TestClient(app, headers=headers)` |
| A test that something is refused needs the anonymous client | `exit code 1` | `def test_vault_requires_a_token(auth_client):`<br>`response = auth_client.get("/vault")` | `# path: fastapi-in-14-days/practice/day-08/05-tests-with-a-logged-in-user/fixture_choice_bug.py`<br>`def test_vault_requires_a_token(client):`<br>`response = client.get("/vault")` |

## Exercise

**An admin client** (`exercise_1_admin_client.py`)

- Given: an app whose GET /role returns the X-Role header
- Task: write an admin_client fixture that sends X-Role: admin, and a test that GET /role returns admin; run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-08/05-tests-with-a-logged-in-user/exercise_1_admin_client.py
from typing import Annotated
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient

app = FastAPI()
Role = Annotated[str, Header()]

@app.get("/role")
def role(x_role: Role = "guest") -> dict:
    """Give back the X-Role header."""
    return {"role": x_role}

@pytest.fixture
def admin_client():
    """A client that says it's an admin."""
    headers = {"X-Role": "admin"}
    return TestClient(app, headers=headers)

def test_admin(admin_client):
    answer = admin_client.get("/role").json()
    assert answer == {"role": "admin"}

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why does auth client make a token directly, and not call slash auth slash login?**
   Speed and focus: no slow password hashing in every test, and the login tests already test login.
2. **Which tests prove the protection works, and which prove the public routes still work?**
   Protected routes require a token, and public routes stay public.

## Try it

In app/main.py, remove dependencies equals protected from the projects router, run the tests, and see which test notices. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
