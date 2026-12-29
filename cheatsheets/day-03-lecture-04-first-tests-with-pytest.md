# Day 3, Lecture 4: Your first tests with pytest

*FastAPI in 14 Days · Day 3 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Write the first tests: functions named `test_...` with `assert`, a `TestClient` that calls the app without a server, and a fixture that resets the store.

## Key ideas

- pytest runs only functions whose names start with `test_`, in files named `test_*.py`.
- `client = TestClient(app)` and `client.get("/health")` call the app directly, with no server running.
- `@pytest.fixture` gives each test what it needs, fresh; `autouse=True` runs it before every test.
- When a test fails, read which side is wrong: the code or the test.
- `python -m pytest -q` runs every test in `tests/`.

## Commands

```bash
mkdir -p practice/day-03/04-first-tests-with-pytest
python practice/day-03/04-first-tests-with-pytest/example_d03_l04_01.py
python practice/day-03/04-first-tests-with-pytest/example_d03_l04_02.py
python practice/day-03/04-first-tests-with-pytest/name_bug.py
python practice/day-03/04-first-tests-with-pytest/expect_bug.py
python practice/day-03/04-first-tests-with-pytest/exercise_1_test.py
python -m pytest -q
```

## Examples

### `example_d03_l04_01.py`: a test is a function starting with test_, with asserts

```python
# path: fastapi-in-14-days/practice/day-03/04-first-tests-with-pytest/example_d03_l04_01.py
import pytest

def test_addition():
    # assert x fails the test unless x is true.
    assert 1 + 1 == 2

def test_upper():
    assert "ok".upper() == "OK"

# __name__ is "__main__" when this file is run:
if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    # pytest.main(args) runs pytest, like the command.
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
2 passed in 0.01s
exit code 0
```

Two dots, one per passing test, two passed, and exit code zero: zero means everything passed.

### `example_d03_l04_02.py`: a fixture gives each test what it needs, fresh

```python
# path: fastapi-in-14-days/practice/day-03/04-first-tests-with-pytest/example_d03_l04_02.py
import pytest

# @pytest.fixture: a test gets it by naming it:
@pytest.fixture
def numbers():
    """A fresh list of three numbers."""
    return [1, 2, 3]

def test_append(numbers):
    numbers.append(4)
    assert len(numbers) == 4

def test_fresh(numbers):
    assert len(numbers) == 3

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
2 passed in 0.01s
exit code 0
```

Yes, exit code zero. The fixture runs again for every test, so the second test gets a fresh list of three.

## Workbase: what this lecture adds

### `pytest.ini`: as it stands at the end of this lecture

```ini
# path: fastapi-in-14-days/pytest.ini
[pytest]
pythonpath = .
testpaths = tests
```

### `tests/conftest.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/conftest.py
from itertools import count
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.routers import projects

# autouse=True runs the fixture before every test:
@pytest.fixture(autouse=True)
def reset_store():
    """Empty the store before every test."""
    projects._projects.clear()
    projects._ids = count(1)

@pytest.fixture
def client():
    """A test client for the app."""
    return TestClient(app)
```

### `tests/test_health.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_health.py

def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

### `tests/test_projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_projects.py

def test_create_project(client):
    response = client.post(
        "/projects", json={"name": "Alpha"}
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }

def test_response_hides_internal_fields(client):
    response = client.post(
        "/projects", json={"name": "Alpha"}
    )
    assert "internal_note" not in response.json()

def test_short_name_is_rejected(client):
    response = client.post(
        "/projects", json={"name": "ab"}
    )
    assert response.status_code == 422

def test_missing_project_returns_404(client):
    response = client.get("/projects/999")
    assert response.status_code == 404
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
.....                                                                    [100%]
5 passed in 0.05s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Pytest only runs functions whose names start with test_ | `exit code 5` | `def check_addition():` | `# path: fastapi-in-14-days/practice/day-03/04-first-tests-with-pytest/name_bug.py`<br>`def test_addition():` |
| When a test fails, read which side is wrong: the code or the test | `exit code 1` | `assert response.status_code == 200` | `# path: fastapi-in-14-days/practice/day-03/04-first-tests-with-pytest/expect_bug.py`<br>`assert response.status_code == 201` |

## Exercise

**Test a route** (`exercise_1_test.py`)

- Given: an app with GET /ping returning {'pong': True}
- Task: write a test that checks the status code and the body, and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-03/04-first-tests-with-pytest/exercise_1_test.py
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/ping")
def ping() -> dict:
    """Answer with pong."""
    return {"pong": True}

def test_ping():
    response = TestClient(app).get("/ping")
    assert response.status_code == 200
    assert response.json() == {"pong": True}

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why does reset store run before every test?**
   So every test starts with an empty store and ids from one, whatever the tests before it did.
2. **What does TestClient let you do that curl doesn't?**
   Call the app from Python, with no server running, and check the answers with assert, automatically.

## Try it

Change Alpha to Beta in test create project, run the tests, read the failure, and fix it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
