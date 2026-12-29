# Day 7, Lecture 4: Tests for registration

*FastAPI in 14 Days · Day 7 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test registration, including that the password never appears anywhere it shouldn't.

## Key ideas

- A test can prove a secret never appears: search `response.text` for it.
- Check the stored hash starts with exactly `$argon2id$`.
- Search the response's text, not a method: `"pass" in response.text`, not `response.json`.
- Registering twice is a 409; an invalid email is a 422.
- Every test gets a fresh database, so the same email can be used in each.

## Commands

```bash
mkdir -p practice/day-07/04-tests-for-registration
python practice/day-07/04-tests-for-registration/example_d07_l04_01.py
python practice/day-07/04-tests-for-registration/prefix_bug.py
python practice/day-07/04-tests-for-registration/method_bug.py
python practice/day-07/04-tests-for-registration/exercise_1_bad_emails.py
python -m pytest -q
```

## Examples

### `example_d07_l04_01.py`: a test that proves a secret never appears

```python
# path: fastapi-in-14-days/practice/day-07/04-tests-for-registration/example_d07_l04_01.py
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/safe")
def safe() -> dict:
    """Give the user without a password."""
    return {"email": "ana@example.com"}

@app.get("/leaky")
def leaky() -> dict:
    """Give the user, password included."""
    user = {"email": "ana@example.com"}
    user["password"] = "s3cret-pass"
    return user

client = TestClient(app)
PATHS = ["/safe", "/leaky"]

@pytest.mark.parametrize("path", PATHS)
def test_no_password(path):
    response = client.get(path)
    assert "password" not in response.text

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
.F                                                                       [100%]
=================================== FAILURES ===================================
___________________________ test_no_password[/leaky] ___________________________
path = '/leaky'
    @pytest.mark.parametrize("path", PATHS)
    def test_no_password(path):
        response = client.get(path)
>       assert "password" not in response.text
E       assert 'password' not in '{"email":"a...3cret-pass"}'
E         
E         'password' is contained here:
E           {"email":"ana@example.com","password":"s3cret-pass"}
E         ?                             ++++++++
practice/day-07/04-tests-for-registration/example_d07_l04_01.py:26: AssertionError
=========================== short test summary info ============================
...
```

One passed, one failed, the leaky one, with exit code one. Searching the whole response text catches a password under any key, even a nested one.

## Workbase: what this lecture adds

### `tests/test_auth.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_auth.py
from sqlalchemy import select
from app.core.security import (
    hash_password,
    verify_password,
)
from app.models.user import User

REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}

def test_register_hides_the_password(client):
    response = client.post(
        "/auth/register", json=REGISTRATION
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "email": "ana@example.com",
        "full_name": "Ana Silva",
    }
    assert "password" not in response.text

def test_password_is_stored_as_a_hash(client, db):
    client.post(
        "/auth/register", json=REGISTRATION
    )
    user = db.scalars(select(User)).one()
    assert user.hashed_password != "s3cret-pass"
    assert user.hashed_password.startswith(
        "$argon2id$"
    )

def test_invalid_email_is_rejected(client):
    response = client.post(
        "/auth/register",
        json={
            **REGISTRATION,
            "email": "not-an-email",
        },
    )
    assert response.status_code == 422

def test_password_hashing_round_trip():
    hashed = hash_password("s3cret-pass")
    assert verify_password("s3cret-pass", hashed)
    assert not verify_password("wrong", hashed)
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
......................                                                   [100%]
22 passed in 1.01s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Assert the exact prefix: argon2id | `exit code 1` | `assert hashed.startswith("$argon2$")` | `# path: fastapi-in-14-days/practice/day-07/04-tests-for-registration/prefix_bug.py`<br>`assert hashed.startswith("$argon2id$")` |
| Search the response's text, not a method | `exit code 1` | `assert "hashed_password" not in response.json` | `# path: fastapi-in-14-days/practice/day-07/04-tests-for-registration/method_bug.py`<br>`assert "hashed_password" not in response.text` |

## Exercise

**Rejected emails** (`exercise_1_bad_emails.py`)

- Given: an app with POST /signup that takes an EmailStr
- Task: write one parametrized test that checks nope, ana@ and @example.com all get 422, and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-07/04-tests-for-registration/exercise_1_bad_emails.py
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, EmailStr

class Signup(BaseModel):
    """What a client sends to sign up."""
    email: EmailStr
app = FastAPI()

@app.post("/signup")
def signup(data: Signup) -> dict:
    """Sign a user up."""
    return {"email": data.email}

client = TestClient(app)
BAD = ["nope", "ana@", "@example.com"]

@pytest.mark.parametrize("email", BAD)
def test_bad_email(email):
    body = {"email": email}
    response = client.post("/signup", json=body)
    assert response.status_code == 422

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which test proves a stolen database wouldn't reveal passwords?**
   Password is stored as a hash: it reads the stored value, and it's an Argon2id hash.
2. **Which test proves the API can't leak a password by mistake?**
   Register hides the password: the word password appears nowhere in the response.

## Try it

Add hashed password, a str, to UserRead. Run the tests and see which one catches it. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
