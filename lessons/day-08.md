# Day 8: Login, JWT and protected endpoints

**Today's working output:** users can log in and receive a token. Every Workbase endpoint except `/health`, registration and login now requires that token. The Authorize button works in Swagger.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate that uses the server assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

---

## Lecture 1: How tokens work, and a secret key (about 12 min)

After login, the server hands the client a **token**. The client sends it back with every request, in a header: `Authorization: Bearer <token>`. The server checks the token instead of asking for the password again.

We use a **JWT** (JSON Web Token). It has three parts separated by dots: a header, a payload with **claims** (our user's id, `sub`, and an expiry time, `exp`), and a **signature**.

Two facts you must remember:

1. **A JWT is signed, not encrypted.** Anyone holding a token can read its payload. Never put secrets in it. The signature only proves the server created it and nobody changed it.
2. **Whoever knows the secret key can forge tokens for any user.** The key must be long, random, and never committed to Git.

The key and the token lifetime come from settings. Update `requirements.txt` (PyJWT signs tokens, `python-multipart` lets FastAPI read the login form) and install:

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
```

```bash
pip install -r requirements.txt
```

Replace `app/core/config.py`. The settings refuse to load if the key is too short or still the placeholder, so a forgotten key stops the app at startup instead of silently shipping an insecure one:

<!-- file: app/core/config.py -->
```python
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("secret_key")
    @classmethod
    def reject_placeholder(cls, value: str) -> str:
        if value.startswith("change-me"):
            raise ValueError("Set a real SECRET_KEY in .env (see the Day 8 lesson)")
        return value


settings = Settings()
```

Replace `.env.example`. It is committed, so it holds a placeholder, never a real key:

<!-- file: .env.example -->
```
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
SECRET_KEY=change-me-then-generate-a-real-key-with-the-command-in-the-lesson
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Copy it over your `.env`, then replace the placeholder in `.env` with a real random key:

```bash
cp .env.example .env
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')|" .env
```

**Validate**
```bash
python -c "from app.core.config import settings; print(len(settings.secret_key) >= 32, settings.access_token_expire_minutes)"
```
Expected: `True 30`.

**Recap**
1. If a JWT is not encrypted, what stops a user from editing their own token?
2. Why must `.env` never be committed, while `.env.example` is?
3. Why do we want the app to fail at startup when the key is missing?

**Try it:** run `grep SECRET_KEY .env` and check that your key is random. Then run `SECRET_KEY=change-me-then-generate-a-real-key python -c "from app.core.config import settings"` and read the error.

---

## Lecture 2: Creating and reading tokens (about 12 min)

Two functions, added to the security file: one makes a token for a user id, and one turns a token back into a user id. The second returns `None` for anything wrong with the token: a bad signature, an expired token, or garbage. That way the rest of the app has one thing to check.

Replace `app/core/security.py`:

<!-- file: app/core/security.py -->
```python
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return _password_hash.verify(password, hashed_password)


# Used when a login names an email that does not exist, so that case takes as long as a wrong password.
DUMMY_HASH = hash_password("not-a-real-password")


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
```

**Validate**
```bash
python -c 'from app.core.security import create_access_token, decode_access_token; t = create_access_token(7); print(t.count(".")); print(decode_access_token(t)); print(decode_access_token(t + "x"))'
```
Expected, one per line: `2` (three parts, two dots), `7`, and `None` (a tampered token is rejected).

**Recap**
1. Why do we pass `algorithms=[ALGORITHM]` when decoding?
2. What happens to a token after `exp`?
3. Why does `decode_access_token` return `None` for every kind of failure?

**Try it:** run `python -c 'import jwt; from app.core.security import create_access_token; print(jwt.decode(create_access_token(7), options={"verify_signature": False}))'` and read the payload. This is why you never put secrets in a token.

---

## Lecture 3: The login endpoint (about 15 min)

Login takes an email and a password, and returns a token. It uses the standard OAuth2 "password flow" form, which sends the fields `username` and `password`. In our API `username` is the email. Using the standard form is what makes the Authorize button work in Swagger.

Two security details:
- A wrong password and an unknown email give **the same answer**. Otherwise an attacker can find out which emails have accounts.
- The error carries a `WWW-Authenticate` header, as the HTTP standard requires for a 401.

Create `app/schemas/auth.py`:

<!-- file: app/schemas/auth.py -->
```python
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

Replace `app/routers/auth.py`. `register` is unchanged, and `login` is new:

<!-- file: app/routers/auth.py -->
```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.dependencies import DbSession
from app.models.user import User
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserRead)
def register(data: UserCreate, db: DbSession):
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from None
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    user = db.scalars(select(User).where(User.email == form.username.lower())).first()
    password_ok = verify_password(form.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id))
```

**Validate** (empty database)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}'
curl -s -X POST http://127.0.0.1:8000/auth/login -d "username=ana@example.com&password=s3cret-pass" | python -c 'import sys, json; print(json.load(sys.stdin)["token_type"])'
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/login -d "username=ana@example.com&password=wrong-pass"
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/login -d "username=nobody@example.com&password=whatever1"
```
Expected: `bearer`, then `{"detail":"Incorrect email or password"}` and `401`, then the same message and `401` again.

**Recap**
1. Why return the same error for a wrong password and for an unknown email?
2. Why does the login form use `username` when we log in with an email?
3. What does `DUMMY_HASH` protect against?

**Try it:** in `/docs`, open `POST /auth/login`, click Try it out, and log in. Copy the `access_token` value.

---

## Lecture 4: Protecting the API with `get_current_user` (about 15 min)

Now the token pays off. `get_current_user` is a dependency that reads the token from the request, finds the user, and returns it, or answers 401. Protecting a route is then one line.

`OAuth2PasswordBearer` does two jobs: it extracts the token from the `Authorization` header, and it adds the Authorize button to Swagger.

Replace `app/dependencies.py`:

<!-- file: app/dependencies.py -->
```python
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.project import Project
from app.models.user import User

DbSession = Annotated[Session, Depends(get_db)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_project_or_404(project_id: int, db: DbSession) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]
```

Add an update schema for the user's own profile. Replace `app/schemas/user.py`:

<!-- file: app/schemas/user.py -->
```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class UserUpdate(BaseModel):
    full_name: str = Field(default=None, min_length=1, max_length=100)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
```

Create `app/routers/users.py`. Both routes receive the logged-in user as a parameter, and a user can only ever see or change themselves:

<!-- file: app/routers/users.py -->
```python
from fastapi import APIRouter

from app.dependencies import CurrentUser, DbSession
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def read_me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserRead)
def update_me(data: UserUpdate, user: CurrentUser, db: DbSession):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user
```

Replace `app/main.py`. Whole routers can be protected where they are included, so the project and task routers need no changes:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.dependencies import get_current_user
from app.routers import auth, projects, tasks, users

app = FastAPI(title=settings.app_name, version=settings.app_version)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate** (empty database)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}'
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login -d "username=ana@example.com&password=s3cret-pass" | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')
curl -s -w "\n%{http_code}\n" http://127.0.0.1:8000/users/me
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/users/me
curl -s -w "\n%{http_code}\n" http://127.0.0.1:8000/projects
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/projects
curl -s -w "\n%{http_code}\n" -H "Authorization: Bearer garbage" http://127.0.0.1:8000/projects
curl -s -H "Authorization: Bearer $TOKEN" -X PATCH http://127.0.0.1:8000/users/me -H "Content-Type: application/json" -d '{"full_name": "Ana S."}'
```
Expected, in order:
- `{"detail":"Not authenticated"}` then `401`
- `{"id":1,"email":"ana@example.com","full_name":"Ana Silva"}`
- `{"detail":"Not authenticated"}` then `401`
- `[]`
- `{"detail":"Could not validate credentials"}` then `401`
- `{"id":1,"email":"ana@example.com","full_name":"Ana S."}`

Now do it in the browser. Open `/docs`, click **Authorize**, enter your email as the username and your password, then call `GET /users/me`. It works because Swagger now sends the token for you.

**Recap**
1. What is the difference between "Not authenticated" and "Could not validate credentials"? Who produced each?
2. Why do `/health`, `/auth/register` and `/auth/login` stay public?
3. What stops user A from reading user B's profile through `/users/me`?

**Try it:** call `GET /projects` in `/docs` before and after clicking Authorize.

---

## Lecture 5: Tests with a logged-in user (about 15 min)

Every project and task test now needs a token. Two fixtures: `client` stays anonymous, and `auth_client` is logged in as a test user. To avoid the slow password hashing in every test, the fixture creates the user directly and makes a token with our own `create_access_token`.

Replace `tests/conftest.py`:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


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
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth_client(client, db):
    user = User(email="tester@example.com", full_name="Tester", hashed_password="not-used")
    db.add(user)
    db.commit()
    token = create_access_token(user.id)
    return TestClient(app, headers={"Authorization": f"Bearer {token}"})
```

The project and task tests should now use `auth_client`. Rename the fixture in both files with one command:

```bash
sed -i -E 's/\bclient\b/auth_client/g' tests/test_projects.py tests/test_tasks.py
```

Create `tests/test_login.py`:

<!-- file: tests/test_login.py -->
```python
REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}
LOGIN = {"username": "ana@example.com", "password": "s3cret-pass"}


def _token(client):
    client.post("/auth/register", json=REGISTRATION)
    return client.post("/auth/login", data=LOGIN).json()["access_token"]


def test_login_returns_a_bearer_token(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data=LOGIN)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_wrong_password_is_rejected(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data={**LOGIN, "password": "wrong-pass"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_unknown_email_gets_the_same_answer(client):
    response = client.post("/auth/login", data={**LOGIN, "username": "nobody@example.com"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_token_opens_the_me_endpoint(client):
    token = _token(client)
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_protected_routes_require_a_token(client):
    assert client.get("/projects").status_code == 401
    assert client.post("/projects", json={"name": "Alpha"}).status_code == 401
    assert client.get("/tasks/1").status_code == 401
    assert client.get("/users/me").status_code == 401


def test_public_routes_stay_public(client):
    assert client.get("/health").status_code == 200
    assert client.post("/auth/register", json=REGISTRATION).status_code == 201


def test_patch_me_updates_only_the_name(auth_client):
    response = auth_client.patch("/users/me", json={"full_name": "New Name"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "New Name"
    assert response.json()["email"] == "tester@example.com"
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `29 passed`.

**Recap**
1. Why does `auth_client` create a token directly and not call `/auth/login`?
2. Which tests prove the protection works, and which prove the public routes still work?

**Try it:** in `app/main.py`, remove `dependencies=protected` from the projects router, run the tests, and see which test notices. Then undo.

---

## Daily exercise

Set `ACCESS_TOKEN_EXPIRE_MINUTES=1` in `.env` (not in `.env.example`). Restart the server, log in, call `/users/me`, wait over a minute and call it again. The second call must return 401. Then set the value back to 30.

## Daily challenge

Write tests proving that each of these returns 401 on `GET /users/me`:
- a malformed token (`Bearer not-a-token`)
- an expired token (hint: `monkeypatch.setattr(settings, "access_token_expire_minutes", -5)` before creating it)
- a token for a user that no longer exists

## Done when

- A user can register, log in, click Authorize in Swagger and call `/users/me`
- Unauthenticated requests to every protected route return 401
- `/health`, `/auth/register` and `/auth/login` stay public, and `python -m pytest` passes
- No secret is committed: `.env` is ignored, and `.env.example` holds only a placeholder
- Your work is committed. Run `scripts/student-finish-day.sh 8`.
