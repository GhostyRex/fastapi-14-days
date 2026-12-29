# Day 8, Lecture 3: The login endpoint

*FastAPI in 14 Days · Day 8 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> `POST /auth/login` checks the email and password from a form and returns an access token.

## Key ideas

- `OAuth2PasswordRequestForm = Depends()` reads `username` and `password` as form fields: send the email as `username`.
- A wrong email or password is the same 401, with `WWW-Authenticate: Bearer` in `HTTPException(headers=...)`.
- Always run the slow `verify`, even for an unknown email (against a dummy hash), so timing reveals nothing.
- Lowercase the email at login, as at registration.
- `curl -s -d 'username=...&password=...' URL` sends a form.

## Commands

```bash
mkdir -p practice/day-08/03-the-login-endpoint
python practice/day-08/03-the-login-endpoint/example_d08_l03_01.py
python practice/day-08/03-the-login-endpoint/example_d08_l03_02.py
python practice/day-08/03-the-login-endpoint/timing_bug.py
python practice/day-08/03-the-login-endpoint/case_bug.py
python practice/day-08/03-the-login-endpoint/exercise_1_login.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-08/03-the-login-endpoint/ana.json http://127.0.0.1:8000/auth/register
curl -s -o practice/day-08/03-the-login-endpoint/token.json -d username=ana@example.com -d password=s3cret-pass http://127.0.0.1:8000/auth/login
python practice/day-08/03-the-login-endpoint/read_token.py token_type
curl -s -w '\n%{http_code}\n' -d username=ana@example.com -d password=wrong-pass http://127.0.0.1:8000/auth/login
curl -s -w '\n%{http_code}\n' -d username=nobody@example.com -d password=whatever1 http://127.0.0.1:8000/auth/login
rm practice/day-08/03-the-login-endpoint/token.json
```

## Examples

### `example_d08_l03_01.py`: the login form: username and password, as form fields

```python
# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/example_d08_l03_01.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import (
    OAuth2PasswordRequestForm,
)
from fastapi.testclient import TestClient

app = FastAPI()

# OAuth2PasswordRequestForm reads username and password.
# Depends() alone builds the type: here, the form.
Form = Annotated[
    OAuth2PasswordRequestForm, Depends()
]

@app.post("/login")
def login(form: Form) -> dict:
    """Give back the username."""
    return {"username": form.username}

client = TestClient(app)
fields = {"username": "ana@example.com"}
fields["password"] = "x"

# client.post(path, data=d) sends d as form fields.
print(client.post("/login", data=fields).json())
response = client.post("/login", json=fields)
print(response.status_code)
```

Output:

```text
{'username': 'ana@example.com'}
422
```

The username, then four twenty two. The standard form is form fields, not JSON. It's what Swagger's Authorize button sends, which is why we use it. In Workbase, username is the email.

### `example_d08_l03_02.py`: HTTPException can carry headers

```python
# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/example_d08_l03_02.py
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/secret")
def secret() -> dict:
    """Refuse everyone."""
    # HTTPException(..., headers=h) adds headers h.
    raise HTTPException(
        status_code=401,
        detail="Incorrect email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

response = TestClient(app).get("/secret")
print(response.status_code, response.json())

# response.headers: the reply's headers, any case.
print(response.headers["www-authenticate"])
```

Output:

```text
401 {'detail': 'Incorrect email or password'}
Bearer
```

Four oh one with the detail, then Bearer. The header tells the client which kind of credentials to send.

## Workbase: what this lecture adds

### `ana.json`: Ana registers

```json
{"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}
```

### `read_token.py`: reads a field from the saved login answer

```python
# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/read_token.py
import json
import sys
from pathlib import Path

answer = Path(__file__).parent / "token.json"

# json.loads(text) reads the JSON in a string.
data = json.loads(answer.read_text())

# sys.argv[1]: the first word after the file name.
print(data[sys.argv[1]])
```

### `app/schemas/auth.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/auth.py
from pydantic import BaseModel

class Token(BaseModel):
    """What a successful login gives back."""
    access_token: str
    token_type: str = "bearer"
```

### `app/routers/auth.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/auth.py
from typing import Annotated
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import (
    OAuth2PasswordRequestForm,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.dependencies import DbSession
from app.models.user import User
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserRead,
)

def register(data: UserCreate, db: DbSession):
    """Create a user, or answer 409."""
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(
            data.password
        ),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        ) from None
    db.refresh(user)
    return user

@router.post("/login", response_model=Token)
def login(
    form: Annotated[
        OAuth2PasswordRequestForm, Depends()
    ],
    db: DbSession,
):
    """Give a token, or answer 401."""
    user = db.scalars(
        select(User).where(
            User.email == form.username.lower()
        )
    ).first()
    password_ok = verify_password(
        form.password,
        (
            user.hashed_password

            if user
            else DUMMY_HASH
        ),
    )

    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )
    return Token(
        access_token=create_access_token(user.id)
    )
```

## Validate

```bash
curl -s -o /dev/null --json @practice/day-08/03-the-login-endpoint/ana.json http://127.0.0.1:8000/auth/register
```

Expected:

```text

```

```bash
curl -s -o practice/day-08/03-the-login-endpoint/token.json -d username=ana@example.com -d password=s3cret-pass http://127.0.0.1:8000/auth/login
```

Expected:

```text

```

```bash
python practice/day-08/03-the-login-endpoint/read_token.py token_type
```

Expected:

```text
bearer
```

```bash
curl -s -w '\n%{http_code}\n' -d username=ana@example.com -d password=wrong-pass http://127.0.0.1:8000/auth/login
```

Expected:

```text
{"detail":"Incorrect email or password"}
401
```

```bash
curl -s -w '\n%{http_code}\n' -d username=nobody@example.com -d password=whatever1 http://127.0.0.1:8000/auth/login
```

Expected:

```text
{"detail":"Incorrect email or password"}
401
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Always run the slow verify, even for an unknown email | `False` | `if stored is None:`<br>`return False`<br>`return password_hash.verify(password, stored)` | `# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/timing_bug.py`<br>`hashed = stored or DUMMY_HASH`<br>`ok = password_hash.verify(password, hashed)`<br>`return stored is not None and ok` |
| Lowercase the email at login, as at registration | `False` | `return users.get(username)` | `# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/case_bug.py`<br>`return users.get(username.lower())` |

## Exercise

**One answer for both mistakes** (`exercise_1_login.py`)

- Given: plain passwords, for this exercise only: ana@example.com uses tulip
- Task: write POST /login with the password form, answering 401 with the same detail for a wrong password and an unknown email; print three status codes
- Expected: `200 / 401 / 401` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-08/03-the-login-endpoint/exercise_1_login.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi import HTTPException
from fastapi.security import (
    OAuth2PasswordRequestForm,
)
from fastapi.testclient import TestClient

app = FastAPI()
passwords = {"ana@example.com": "tulip"}
Form = Annotated[
    OAuth2PasswordRequestForm, Depends()
]

@app.post("/login")
def login(form: Form) -> dict:
    """Give a token, or answer 401."""
    known = passwords.get(form.username)

    if known != form.password:
        detail = "Incorrect email or password"
        raise HTTPException(401, detail)
    return {"access_token": "ok"}

client = TestClient(app)
tries = [("ana@example.com", "tulip")]
tries += [("ana@example.com", "rose")]
tries += [("bob@example.com", "tulip")]

for username, password in tries:
    data = {"username": username}
    data["password"] = password
    response = client.post("/login", data=data)
    print(response.status_code)
```

</details>

## Recap

1. **Why return the same error for a wrong password and an unknown email?**
   So an attacker can't find out which emails have accounts.
2. **Why does the login form say username when we log in with an email?**
   It's the standard OAuth2 form, which Swagger's Authorize button sends. Our username is the email.
3. **What does the dummy hash protect against?**
   Timing. Without it, an unknown email answers much faster, and that gives it away.

## Try it

Start the server, open slash docs, open post slash auth slash login, click Try it out, and log in as Ana. Look at the access token.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
