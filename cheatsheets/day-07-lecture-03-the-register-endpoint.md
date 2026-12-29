# Day 7, Lecture 3: The register endpoint and duplicate emails

*FastAPI in 14 Days · Day 7 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> `POST /auth/register` creates a user with a hashed password, and answers 409 for an email already taken.

## Key ideas

- Let the database enforce uniqueness (`unique=True`), and catch `IntegrityError` on commit.
- After an `IntegrityError`, `db.rollback()` before using the session again.
- `raise HTTPException(409, ...) from None` hides the exception we already handled.
- `response_model=UserRead` filters out everything it doesn't declare, the hash included.
- `ANA@EXAMPLE.COM` is the same user as `ana@example.com`: emails are stored in lower case.

## Commands

```bash
mkdir -p practice/day-07/03-the-register-endpoint
python practice/day-07/03-the-register-endpoint/example_d07_l03_01.py
python practice/day-07/03-the-register-endpoint/example_d07_l03_02.py
python practice/day-07/03-the-register-endpoint/rollback_bug.py
python practice/day-07/03-the-register-endpoint/leak_bug.py
python practice/day-07/03-the-register-endpoint/exercise_1_duplicate.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -w '\n%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/ana.json http://127.0.0.1:8000/auth/register
curl -s -w '\n%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/ana-again.json http://127.0.0.1:8000/auth/register
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/nope.json http://127.0.0.1:8000/auth/register
PYTHONPATH=. python practice/day-07/03-the-register-endpoint/check_stored.py
```

## Examples

### `example_d07_l03_01.py`: let the database enforce uniqueness, and catch IntegrityError

```python
# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/example_d07_l03_01.py
from sqlalchemy import String, create_engine
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class User(Base):
    """A user, with a unique email."""
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
ANA = "ana@example.com"

with Session(engine) as session:
    session.add(User(email=ANA))
    session.commit()
    session.add(User(email=ANA))

    try:
        session.commit()
    except IntegrityError as error:
        # rollback() undoes the failed changes.
        session.rollback()
        # error.orig: the database's own error.
        print(error.orig)
    count = select(func.count()).select_from(User)
    print(session.scalar(count))
```

Output:

```text
UNIQUE constraint failed: users.email
1
```

unique constraint failed: users dot email, and one user. Checking first and saving after is two steps, and two requests arriving at the same moment could both pass the check. The database's refusal is one step, so nothing slips between.

### `example_d07_l03_02.py`: raise ... from None hides the exception we already handled

```python
# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/example_d07_l03_02.py
USERS: dict[str, str] = {}

def find(email: str) -> str:
    """The user with this email."""

    try:
        return USERS[email]
    except KeyError:
        # raise E from None hides the KeyError behind E.
        raise LookupError("No user") from None

try:
    find("ana@example.com")
except LookupError as error:
    print(error, error.__suppress_context__)
```

Output:

```text
No user True
```

No user, true. From None says the key error isn't part of the story, so a traceback shows only our error, without during handling of the above exception. In register, the integrity error is expected and handled: the four oh nine is the whole story.

## Workbase: what this lecture adds

### `ana.json`: Ana registers

```json
{"email": "Ana@Example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}
```

### `ana-again.json`: the same email, in capitals

```json
{"email": "ANA@EXAMPLE.COM", "full_name": "Another Ana", "password": "other-pass"}
```

### `nope.json`: an invalid email

```json
{"email": "nope", "full_name": "Ana", "password": "s3cret-pass"}
```

### `check_stored.py`: reads the stored hash

```python
# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/check_stored.py
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.user import User

query = select(User.hashed_password)

with SessionLocal() as session:
    # scalars(q).one(): the only result, or an error.
    stored = session.scalars(query).one()

print(stored[:10])
```

### `app/routers/auth.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/auth.py
from fastapi import (
    APIRouter,
    HTTPException,
    status,
)
from sqlalchemy.exc import IntegrityError
from app.core.security import hash_password
from app.dependencies import DbSession
from app.models.user import User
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
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.routers import auth, projects, tasks

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s -w '\n%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/ana.json http://127.0.0.1:8000/auth/register
```

Expected:

```text
{"id":1,"email":"ana@example.com","full_name":"Ana Silva"}
201
```

```bash
curl -s -w '\n%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/ana-again.json http://127.0.0.1:8000/auth/register
```

Expected:

```text
{"detail":"Email already registered"}
409
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-07/03-the-register-endpoint/nope.json http://127.0.0.1:8000/auth/register
```

Expected:

```text
422
```

```bash
PYTHONPATH=. python practice/day-07/03-the-register-endpoint/check_stored.py
```

Expected:

```text
$argon2id$
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| After IntegrityError, roll back before using the session again | `(Background on this error at: https://sqlalche.me/e/21/gkpj) (Background on this error at:` |  | `# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/rollback_bug.py`<br>`session.rollback()` |
| Response_model filters out everything it doesn't declare | `True` | `@app.post("/register")` | `# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/leak_bug.py`<br>`@app.post("/register", response_model=UserRead)` |

## Exercise

**Two oh one or four oh nine** (`exercise_1_duplicate.py`)

- Given: a users table whose email is unique
- Task: write add_user, which commits, and on IntegrityError rolls back and returns 409, otherwise 201; print the result for the same email twice
- Expected: `201 / 409` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-07/03-the-register-endpoint/exercise_1_duplicate.py
from sqlalchemy import String, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class User(Base):
    """A user, with a unique email."""
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
session = Session(engine)

def add_user(email: str) -> int:
    """Save a user; give 201, or 409 if taken."""
    session.add(User(email=email))

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return 409
    return 201

print(add_user("ana@example.com"))
print(add_user("ana@example.com"))
```

</details>

## Recap

1. **Why is the response missing password and hashed password, even though the User object has one?**
   response model is UserRead, and UserRead declares neither.
2. **Why is it safer to let the database enforce uniqueness than to check first?**
   Checking and saving are two steps, and two requests could both pass the check. The database refuses in one step.
3. **Why four oh nine, and not four hundred or four twenty two?**
   The request is well formed and valid. It conflicts with something that already exists.

## Try it

Start the server, and register a second user with a different email. It gets id two.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
