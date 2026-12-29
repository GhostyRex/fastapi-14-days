# Day 4, Lecture 1: The database connection

*FastAPI in 14 Days · Day 4 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Connect to SQLite with SQLAlchemy: an engine from a URL, a session factory, and a `get_db` that always closes its session.

## Key ideas

- `create_engine(settings.database_url)` connects from a URL such as `sqlite:///./workbase.db`.
- SQLite needs `connect_args={"check_same_thread": False}`, because FastAPI uses several threads.
- `SessionLocal = sessionmaker(bind=engine)` makes sessions; one session is one conversation with the database.
- `get_db` opens a session, `yield`s it, and closes it in `finally`, even when the request fails.
- Without `try`/`finally`, a failure skips the cleanup and the connection stays open.

## Commands

```bash
mkdir -p practice/day-04/01-the-database-connection
python practice/day-04/01-the-database-connection/example_d04_l01_01.py
python practice/day-04/01-the-database-connection/example_d04_l01_02.py
cp .env.example .env
python practice/day-04/01-the-database-connection/thread_bug.py
python practice/day-04/01-the-database-connection/finally_bug.py
python practice/day-04/01-the-database-connection/exercise_1_cleanup.py
python -c 'from sqlalchemy import literal, select; from app.core.database import engine; print(engine.connect().scalar(select(literal(1))))'
```

## Examples

### `example_d04_l01_01.py`: an engine connects to a database from a URL

```python
# path: fastapi-in-14-days/practice/day-04/01-the-database-connection/example_d04_l01_01.py
from sqlalchemy import create_engine
from sqlalchemy import literal, select

# "sqlite://", with nothing after it: a database in memory.
engine = create_engine("sqlite://")

with engine.connect() as connection:
    # select(literal(1)) is the smallest query: give me 1.
    print(connection.scalar(select(literal(1))))

print(engine.dialect.name)
```

Output:

```text
1
sqlite
```

One, then sqlite. With a file path after the slashes, the same code uses a file. The U R L is the only thing that changes between databases.

### `example_d04_l01_02.py`: yield inside try/finally: open, hand over, always close

```python
# path: fastapi-in-14-days/practice/day-04/01-the-database-connection/example_d04_l01_02.py
SESSION = "session"

def get_session():
    """Open a session, hand it over, close it."""
    print("open")

    try:
        # yield hands a value over, and pauses right here.
        yield SESSION
    finally:
        print("close")

gen = get_session()

# next(gen) runs to the yield; gen.close() finishes it.
print("using", next(gen))
gen.close()
```

Output:

```text
open
using session
close
```

open, using session, close. The finally block runs when the generator finishes, whatever happened. FastAPI drives a dependency like this for every request.

## Workbase: what this lecture adds

### `app/core/config.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/config.py
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

class Settings(BaseSettings):
    """The app's settings, read at start-up."""
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8"
    )

settings = Settings()
```

### `.env.example`: as it stands at the end of this lecture

```text
# path: fastapi-in-14-days/.env.example
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
```

### `app/core/database.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/database.py
from collections.abc import Iterator
from sqlalchemy import create_engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Session,
    sessionmaker,
)
from app.core.config import settings

# SQLite only: FastAPI uses several threads, and SQLite refuses to share a connection between threads by default.
connect_args = (
    {"check_same_thread": False}

    if settings.database_url.startswith("sqlite")
    else {}
)
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
)
# sessionmaker(bind=engine) makes a session per call.
SessionLocal = sessionmaker(
    bind=engine, autoflush=False
)
# DeclarativeBase: the parent class of table models:
class Base(DeclarativeBase):
    """The parent of every table model."""

def get_db() -> Iterator[Session]:
    """One session per request, always closed."""
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
```

## Validate

```bash
python -c 'from sqlalchemy import literal, select; from app.core.database import engine; print(engine.connect().scalar(select(literal(1))))'
```

Expected:

```text
1
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| SQLite refuses to share a connection between threads unless check_same_thread is False | `SQLite objects created in a th` | `"demo.db"` | `# path: fastapi-in-14-days/practice/day-04/01-the-database-connection/thread_bug.py`<br>`"demo.db", check_same_thread=False` |
| Without try/finally, a failure skips the cleanup | `False` | `yield SESSION`<br>`closed.append(True)` | `# path: fastapi-in-14-days/practice/day-04/01-the-database-connection/finally_bug.py`<br>`try:`<br>`yield SESSION`<br>`finally:`<br>`closed.append(True)` |

## Exercise

**Open and close** (`exercise_1_cleanup.py`)

- Given: nothing yet
- Task: write a generator that prints start, yields 42, and prints done in a finally block; take the value, print it, then close the generator
- Expected: `start / 42 / done` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-04/01-the-database-connection/exercise_1_cleanup.py
VALUE = 42

def resource():
    """Hand over VALUE, then clean up."""
    print("start")

    try:
        yield VALUE
    finally:
        print("done")

gen = resource()
print(next(gen))
gen.close()
```

</details>

## Recap

1. **Why does the connection need check same thread false with SQLite?**
   SQLite refuses to use a connection from another thread by default, and FastAPI uses several threads.
2. **Why does get D B use try and finally?**
   So the session is closed after every request, even when the request fails.

## Try it

Run L S, and find the new workbase dot D B file. Your whole database is that one file.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
