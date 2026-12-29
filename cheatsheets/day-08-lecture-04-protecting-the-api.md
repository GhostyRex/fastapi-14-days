# Day 8, Lecture 4: Protecting the API with get_current_user

*FastAPI in 14 Days · Day 8 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Require a valid token everywhere except registration, login and health, with one `get_current_user` dependency.

## Key ideas

- `OAuth2PasswordBearer(tokenUrl="/auth/login")` extracts the token, or answers 401.
- `get_current_user` decodes the token and loads the user, or answers 401.
- `app.include_router(router, dependencies=[Depends(get_current_user)])` protects every route in a router.
- A dependencies list holds `Depends(...)`, not bare functions.
- The header is `Authorization: Bearer <token>`: Bearer, a space, then the token.

## Commands

```bash
mkdir -p practice/day-08/04-protecting-the-api
python practice/day-08/04-protecting-the-api/example_d08_l04_01.py
python practice/day-08/04-protecting-the-api/example_d08_l04_02.py
python practice/day-08/04-protecting-the-api/depends_bug.py
python practice/day-08/04-protecting-the-api/bearer_bug.py
python practice/day-08/04-protecting-the-api/exercise_1_current_user.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-08/04-protecting-the-api/ana.json http://127.0.0.1:8000/auth/register
curl -s -o practice/day-08/04-protecting-the-api/token.json -d username=ana@example.com -d password=s3cret-pass http://127.0.0.1:8000/auth/login
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/users/me
curl -s --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) http://127.0.0.1:8000/users/me
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/projects
curl -s --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) http://127.0.0.1:8000/projects
curl -s -w '\n%{http_code}\n' --oauth2-bearer garbage http://127.0.0.1:8000/projects
curl -s -X PATCH --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) --json @practice/day-08/04-protecting-the-api/name.json http://127.0.0.1:8000/users/me
rm practice/day-08/04-protecting-the-api/token.json
```

## Examples

### `example_d08_l04_01.py`: OAuth2PasswordBearer extracts the token, or answers 401

```python
# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/example_d08_l04_01.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from fastapi.testclient import TestClient

# OAuth2PasswordBearer reads "Authorization: Bearer t".
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="login"
)
Token = Annotated[str, Depends(oauth2_scheme)]
app = FastAPI()

@app.get("/token")
def read_token(token: Token) -> dict:
    """Give back the token that was sent."""
    return {"token": token}

client = TestClient(app)
headers = {"Authorization": "Bearer abc"}

# client.get(path, headers=h) sends headers h.
answer = client.get("/token", headers=headers)
print(answer.json())
print(client.get("/token").json())
```

Output:

```text
{'token': 'abc'}
{'detail': 'Not authenticated'}
```

The token, abc, without the word Bearer. Then not authenticated, a four oh one, from the scheme itself. Its token URL also tells Swagger where to log in, and adds the Authorize button.

### `example_d08_l04_02.py`: include_router(dependencies=...) protects every route in a router

```python
# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/example_d08_l04_02.py
from fastapi import APIRouter, Depends, FastAPI
from fastapi import HTTPException
from fastapi.testclient import TestClient

def require_key(key: str = "") -> None:
    """Refuse a request without the right key."""

    if key != "open-sesame":
        raise HTTPException(401, "No key")

router = APIRouter()

@router.get("/vault")
def vault() -> dict:
    """Give the gold."""
    return {"gold": 3}

app = FastAPI()
GUARD = [Depends(require_key)]

# include_router(r, dependencies=[...]) guards r.
app.include_router(router, dependencies=GUARD)

@app.get("/health")
def health() -> dict:
    """Say that the service is up."""
    return {"status": "ok"}

client = TestClient(app)
paths = ["/health", "/vault"]
paths += ["/vault?key=open-sesame"]

for path in paths:
    print(client.get(path).status_code)
```

Output:

```text
200
401
200
```

Two hundred, four oh one, two hundred. The vault's function doesn't mention the key at all; the router is guarded where it's included. That's how Workbase protects projects and tasks without changing them.

## Workbase: what this lecture adds

### `ana.json`: Ana registers

```json
{"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}
```

### `name.json`: a new name

```json
{"full_name": "Ana S."}
```

### `read_token.py`: reads a field from the saved login answer

```python
# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/read_token.py
import json
import sys
from pathlib import Path

answer = Path(__file__).parent / "token.json"

# json.loads(text) reads the JSON in a string.
data = json.loads(answer.read_text())

# sys.argv[1]: the first word after the file name.
print(data[sys.argv[1]])
```

### `app/dependencies.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/dependencies.py
from typing import Annotated
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.project import Project
from app.models.user import User

DbSession = Annotated[Session, Depends(get_db)]
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)

def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """The user the token names, or a 401."""
    user_id = decode_access_token(token)
    user = (
        db.get(User, user_id)

        if user_id is not None
        else None
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail=(
                "Could not validate credentials"
            ),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )
    return user
CurrentUser = Annotated[
    User, Depends(get_current_user)
]

def get_project_or_404(
    project_id: int, db: DbSession
) -> Project:
    """The project in the path, or a 404."""
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project
ProjectDep = Annotated[
    Project, Depends(get_project_or_404)
]
```

### `app/schemas/user.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/user.py
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

class UserCreate(BaseModel):
    """What a client sends to register."""
    email: EmailStr
    full_name: str = Field(
        min_length=1, max_length=100
    )
    password: str = Field(
        min_length=1, max_length=128
    )
    # field_validator(name) runs on that field's value:
    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """Store the email in lower case."""
        return value.lower()

class UserUpdate(BaseModel):
    """What users may change about themselves."""
    full_name: str = Field(
        default=None, min_length=1, max_length=100
    )

class UserRead(BaseModel):
    """What a client sees of a user."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    email: str
    full_name: str
```

### `app/routers/users.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/users.py
from fastapi import APIRouter
from app.dependencies import (
    CurrentUser,
    DbSession,
)
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(
    prefix="/users", tags=["users"]
)

@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser):
    """Give the logged-in user."""
    return user

@router.patch("/me", response_model=UserRead)
def update_me(
    data: UserUpdate,
    user: CurrentUser,
    db: DbSession,
):
    """Change the logged-in user's name."""
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.dependencies import get_current_user
from app.routers import (
    auth,
    projects,
    tasks,
    users,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
protected = [Depends(get_current_user)]
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(
    projects.router, dependencies=protected
)
app.include_router(
    tasks.router, dependencies=protected
)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s -o /dev/null --json @practice/day-08/04-protecting-the-api/ana.json http://127.0.0.1:8000/auth/register
```

Expected:

```text

```

```bash
curl -s -o practice/day-08/04-protecting-the-api/token.json -d username=ana@example.com -d password=s3cret-pass http://127.0.0.1:8000/auth/login
```

Expected:

```text

```

```bash
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/users/me
```

Expected:

```text
{"detail":"Not authenticated"}
401
```

```bash
curl -s --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) http://127.0.0.1:8000/users/me
```

Expected:

```text
{"id":1,"email":"ana@example.com","full_name":"Ana Silva"}
```

```bash
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/projects
```

Expected:

```text
{"detail":"Not authenticated"}
401
```

```bash
curl -s --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) http://127.0.0.1:8000/projects
```

Expected:

```text
[]
```

```bash
curl -s -w '\n%{http_code}\n' --oauth2-bearer garbage http://127.0.0.1:8000/projects
```

Expected:

```text
{"detail":"Could not validate credentials"}
401
```

```bash
curl -s -X PATCH --oauth2-bearer $(python practice/day-08/04-protecting-the-api/read_token.py access_token) --json @practice/day-08/04-protecting-the-api/name.json http://127.0.0.1:8000/users/me
```

Expected:

```text
{"id":1,"email":"ana@example.com","full_name":"Ana S."}
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A dependencies list holds Depends(...), not bare functions | `AttributeError: 'function' object has no attribute 'dependency'` | `GUARD = [require_key]` | `# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/depends_bug.py`<br>`GUARD = [Depends(require_key)]` |
| The header is Bearer, a space, then the token | `401` | `headers = {"Authorization": "abc"}` | `# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/bearer_bug.py`<br>`headers = {"Authorization": "Bearer abc"}` |

## Exercise

**Who is it?** (`exercise_1_current_user.py`)

- Given: tokens = {'t-ana': 'Ana'}
- Task: write get_current_user, which reads the bearer token and returns the name or answers 401, and GET /me; print /me's JSON for t-ana and the status code for t-bob
- Expected: `{'name': 'Ana'} / 401` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-08/04-protecting-the-api/exercise_1_current_user.py
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi import HTTPException
from fastapi.security import OAuth2PasswordBearer
from fastapi.testclient import TestClient

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="login"
)
Token = Annotated[str, Depends(oauth2_scheme)]
tokens = {"t-ana": "Ana"}

def get_current_user(token: Token) -> str:
    """The user the token names, or a 401."""

    if token not in tokens:
        detail = "Could not validate credentials"
        raise HTTPException(401, detail)
    return tokens[token]

User = Annotated[str, Depends(get_current_user)]
app = FastAPI()

@app.get("/me")
def me(name: User) -> dict:
    """Give the user's name."""
    return {"name": name}

client = TestClient(app)
ana = {"Authorization": "Bearer t-ana"}
bob = {"Authorization": "Bearer t-bob"}
print(client.get("/me", headers=ana).json())
print(client.get("/me", headers=bob).status_code)
```

</details>

## Recap

1. **What's the difference between not authenticated and could not validate credentials? Who produced each?**
   Not authenticated: no token was sent, and the scheme answered. Could not validate credentials: a token was sent but was no good, and get current user answered.
2. **Why do health, register, and login stay public?**
   Health is for monitoring, and you need register and login to get a token in the first place.
3. **What stops user A reading user B's profile through slash users slash me?**
   There's no id to change. Me is always the user the token belongs to.

## Try it

Start the server, open slash docs, and call get slash projects. Then click Authorize, log in with Ana's email and password, and call it again.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
