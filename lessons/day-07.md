# Day 7: Registration and password security

**Today's working output:** users can register. Their passwords are stored only as secure hashes, duplicate emails are rejected, and no response ever contains a password or a hash.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate that uses the server assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

The `users` table already exists from Day 5, with a unique `email` column and a `hashed_password` column. No new migration is needed today.

---

## Lecture 1: Why we hash passwords, and how (about 15 min)

Three rules, in order of how bad the mistake is:

1. **Never store a password in plain text.** If your database leaks, every account is lost, and so are the user's other accounts, because people reuse passwords.
2. **A fast hash is not enough.** SHA-256 can be computed billions of times per second, so an attacker with a stolen database can try common passwords at that speed.
3. **Use a password hash.** It is deliberately slow and memory-hungry, and it adds a random **salt** to every password, so two users with the same password get different hashes. **Argon2id** is the current recommendation.

You also cannot reverse a hash. To check a login, you hash the attempt and compare.

We use `pwdlib` with Argon2. Update `requirements.txt` (it also adds `email-validator`, which we need in Lecture 2) and install:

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
```

```bash
pip install -r requirements.txt
```

Create `app/core/security.py`. Keeping hashing in one small file means the rest of the app never touches the library directly:

<!-- file: app/core/security.py -->
```python
from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return _password_hash.verify(password, hashed_password)
```

**Validate**
```bash
python -c 'from app.core.security import hash_password, verify_password; h = hash_password("correct horse"); print(h.startswith("$argon2id$")); print(verify_password("correct horse", h)); print(verify_password("wrong", h)); print(h == hash_password("correct horse"))'
```
Expected, one per line: `True`, `True`, `False`, `False`. The last `False` is the salt at work: hashing the same password twice gives two different hashes.

**Recap**
1. Why is SHA-256 a bad choice for passwords, even though it is a strong hash?
2. What is a salt, and what problem does it solve?
3. Why can the server verify a login without ever knowing the original password?

**Try it:** run `python -c 'from app.core.security import hash_password; print(hash_password("pw"))'` twice and compare the two outputs.

---

## Lecture 2: Registration schemas (about 10 min)

Two schemas, because what comes in and what goes out are different things:

- `UserCreate` is what a client sends. It has a `password`.
- `UserRead` is what we send back. It has **no password field of any kind**. Because `response_model` filters every response (Day 3), a password or hash cannot leak, even by accident.

`EmailStr` checks that the email is well-formed. It keeps the part before the `@` as typed, so we also lowercase it ourselves. Otherwise `Ana@x.com` and `ana@x.com` would be two different accounts.

Create `app/schemas/user.py`:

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


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
```

The `max_length=128` on the password is a safety limit: hashing very long inputs is slow, and an attacker could abuse that.

**Validate**
```bash
python -c 'from app.schemas.user import UserCreate; print(UserCreate(email="Ana@Example.com", full_name="Ana", password="x").email)'
```
Expected: `ana@example.com`.

**Recap**
1. Why two separate schemas for users?
2. What does lowercasing the email protect us from?

**Try it:** change `email="Ana@Example.com"` to `email="nope"` and read the error.

---

## Lecture 3: The register endpoint and duplicate emails (about 15 min)

The `email` column has a unique index in the database (from Day 5). We let the database enforce it: try to save, and if the database refuses, return **409 Conflict**. That is safer than checking first and saving after, because two requests arriving at the same moment could both pass the check.

Create `app/routers/auth.py`:

<!-- file: app/routers/auth.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.dependencies import DbSession
from app.models.user import User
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
```

Replace `app/main.py` to include the router. Keep anything you added on Day 1:

<!-- file: app/main.py -->
```python
from fastapi import FastAPI

from app.core.config import settings
from app.routers import auth, projects, tasks

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate** (empty database)
```bash
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "Ana@Example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}'
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "ANA@EXAMPLE.COM", "full_name": "Another Ana", "password": "other-pass"}'
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "nope", "full_name": "Ana", "password": "s3cret-pass"}'
python -c 'from sqlalchemy import text; from app.core.database import engine; c = engine.connect(); print(c.execute(text("select hashed_password from users")).scalar()[:10]); c.close()'
```
Expected: `{"id":1,"email":"ana@example.com","full_name":"Ana Silva"}` then `201`; then `{"detail":"Email already registered"}` then `409`; then `422`; and finally `$argon2id$`, the start of the stored value. The database holds a hash, not your password.

**Recap**
1. Why is the response missing `password` and `hashed_password` even though the `User` object has one?
2. Why is it safer to let the database enforce uniqueness than to check first?
3. Why 409 and not 400 or 422?

**Try it:** register a second user with a different email and check that it gets `id` 2.

---

## Lecture 4: Tests for registration (about 12 min)

The most important tests today prove what must **never** happen.

Create `tests/test_auth.py`:

<!-- file: tests/test_auth.py -->
```python
from sqlalchemy import select

from app.core.security import hash_password, verify_password
from app.models.user import User

REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}


def test_register_returns_the_user_without_any_password(client):
    response = client.post("/auth/register", json=REGISTRATION)
    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "ana@example.com", "full_name": "Ana Silva"}
    assert "password" not in response.text


def test_password_is_stored_as_a_hash(client, db):
    client.post("/auth/register", json=REGISTRATION)
    user = db.scalars(select(User)).one()
    assert user.hashed_password != "s3cret-pass"
    assert user.hashed_password.startswith("$argon2id$")


def test_invalid_email_is_rejected(client):
    response = client.post("/auth/register", json={**REGISTRATION, "email": "not-an-email"})
    assert response.status_code == 422


def test_password_hashing_round_trip():
    hashed = hash_password("s3cret-pass")
    assert verify_password("s3cret-pass", hashed)
    assert not verify_password("wrong", hashed)
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `22 passed`.

**Recap**
1. Which test proves a stolen database would not reveal passwords?
2. Which test proves the API cannot leak a password by mistake?

**Try it:** in `app/schemas/user.py`, rename `UserRead` to include `hashed_password: str`. Run the tests and see which one catches it. Then undo.

---

## Daily exercise

Add password strength rules to `UserCreate`: at least 8 characters, and at least one letter and one digit. Hint: change `min_length` and add a `field_validator("password")` that raises `ValueError` with a clear message. Then update the passwords in your tests if needed.

## Daily challenge

Write a test that proves registering the same email twice returns 409, and that `ANA@example.com` counts as the same email as `ana@example.com`.

## Done when

- `POST /auth/register` works and returns 201
- The database stores only hashes, never the password
- Duplicate emails are rejected with 409
- No response contains `password` or `hashed_password`, and `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 7`.
