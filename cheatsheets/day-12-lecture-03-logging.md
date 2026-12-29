# Day 12, Lecture 3: Logging

*FastAPI in 14 Days · Day 12 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Configure logging once, and log every request in one middleware.

## Key ideas

- A log level filters lines: `INFO` hides `DEBUG`; `LOG_LEVEL` is a setting.
- `logging.config.dictConfig({...})` sets logging up from a dictionary.
- `disable_existing_loggers: False` keeps loggers made earlier.
- `@app.middleware("http")` sees every request: method, path, status and time taken.
- Log `request.url.path`, never the full URL: query strings can hold secrets.

## Commands

```bash
mkdir -p practice/day-12/03-logging
python practice/day-12/03-logging/example_d12_l03_01.py
python practice/day-12/03-logging/example_d12_l03_02.py
python practice/day-12/03-logging/query_bug.py
python practice/day-12/03-logging/existing_bug.py
python practice/day-12/03-logging/exercise_1_request_line.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s http://127.0.0.1:8000/health
curl -s -o /dev/null http://127.0.0.1:8000/workspaces
```

## Examples

### `example_d12_l03_01.py`: a log level: INFO hides DEBUG

```python
# path: fastapi-in-14-days/practice/day-12/03-logging/example_d12_l03_01.py
import logging
import sys

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("workbase")

# DEBUG < INFO: below the level, a line is dropped.
logger.debug("hidden")
logger.info("shown")
```

Output:

```text
INFO workbase: shown
```

Only info, workbase, shown. At level info, debug lines are dropped. Set the level to warning, and info goes too.

### `example_d12_l03_02.py`: HTTP middleware: one place that sees every request

```python
# path: fastapi-in-14-days/practice/day-12/03-logging/example_d12_l03_02.py
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI()
lines = []

# @app.middleware("http") wraps every request:
@app.middleware("http")
async def log_requests(
    request: Request, call_next
):
    """Note each request and its status."""
    # await waits for call_next to finish.
    response = await call_next(request)
    method = request.method
    path = request.url.path
    status = response.status_code
    lines.append(f"{method} {path} -> {status}")
    return response

@app.get("/health")
def health() -> dict:
    """Say that the service is up."""
    return {"status": "ok"}

client = TestClient(app)
client.get("/health")
client.get("/nowhere?token=abc")
print(lines)
```

Output:

```text
['GET /health -> 200', 'GET /nowhere -> 404']
```

Get slash health, two hundred, and get slash nowhere, four oh four. Every request passes through, even ones no route handles. And the token in the query string isn't in the line: path leaves it out.

## Workbase: what this lecture adds

### `app/core/config.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/config.py
from pydantic import Field, field_validator
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

class Settings(BaseSettings):
    """The app's settings, read at start-up."""
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 30
    log_level: str = "INFO"
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8"
    )

    @field_validator("secret_key")
    @classmethod
    def reject_placeholder(
        cls, value: str
    ) -> str:
        """Refuse the placeholder key."""

        if value.startswith("change-me"):
            raise ValueError(
                "Set a real SECRET_KEY in .env"
                " (see the Day 8 lesson)"
            )
        return value

settings = Settings()
```

### `.env.example`: as it stands at the end of this lecture

```text
# path: fastapi-in-14-days/.env.example
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
SECRET_KEY=change-me-then-generate-a-real-key-with-the-command-in-the-lesson
ACCESS_TOKEN_EXPIRE_MINUTES=30
LOG_LEVEL=INFO
```

### `app/core/logging_config.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/logging_config.py
import logging
import logging.config
import time
from fastapi import FastAPI, Request

request_logger = logging.getLogger(
    "workbase.requests"
)

def configure_logging(
    level: str = "INFO",
) -> None:
    """Send log lines to the console."""
    # dictConfig(d) sets logging up from a dictionary.
    logging.config.dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": (
                    "%(asctime)s %(levelname)s"
                    " %(name)s: %(message)s"
                )
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            }
        },
        "root": {
            "level": level,
            "handlers": ["console"],
        },
    })

def add_request_logging(app: FastAPI) -> None:
    """Log every request, and how long it took."""

    @app.middleware("http")
    async def log_requests(
        request: Request, call_next
    ):
        """Log one request after it's answered."""
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (
            time.perf_counter() - started
        ) * 1000
        request_logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.core.errors import (
    register_error_handlers,
)
from app.core.logging_config import (
    add_request_logging,
    configure_logging,
)
from app.dependencies import get_current_user
from app.routers import (
    activity,
    auth,
    comments,
    projects,
    tasks,
    users,
    workspaces,
)

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
register_error_handlers(app)
add_request_logging(app)
protected = [Depends(get_current_user)]
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(
    workspaces.router, dependencies=protected
)
app.include_router(
    projects.router, dependencies=protected
)
app.include_router(
    tasks.router, dependencies=protected
)
app.include_router(
    comments.router, dependencies=protected
)
app.include_router(
    activity.router, dependencies=protected
)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s http://127.0.0.1:8000/health
```

Expected:

```text
{"status":"ok"}
```

```bash
curl -s -o /dev/null http://127.0.0.1:8000/workspaces
```

Expected:

```text

```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Log request.url.path, never the full URL | `True` | `url = request.url` | `# path: fastapi-in-14-days/practice/day-12/03-logging/query_bug.py`<br>`url = request.url.path` |
| Disable_existing_loggers: False keeps loggers made earlier |  |  | `# path: fastapi-in-14-days/practice/day-12/03-logging/existing_bug.py`<br>`"disable_existing_loggers": False,` |

## Exercise

**Format it** (`exercise_1_request_line.py`)

- Given: GET, /health, 200, and 1.234 milliseconds
- Task: write format_request with the format %s %s -> %s (%.1f ms) and print it
- Expected: `GET /health -> 200 (1.2 ms)` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-12/03-logging/exercise_1_request_line.py
LINE = "%s %s -> %s (%.1f ms)"

def format_request(method, path, status, ms):
    """One request, as a log line."""
    # f % (a, b): f with a and b put in, in order.
    return LINE % (method, path, status, ms)

ms = 1.234
line = format_request("GET", "/health", 200, ms)
print(line)
```

</details>

## Recap

1. **Why log the path, but not the query string or the body?**
   They can hold tokens, passwords, and personal data, and logs are read widely and kept long.
2. **What does LOG_LEVEL equals warning change?**
   Info lines, such as the request lines, are no longer written.
3. **Why configure logging once, instead of calling print where you need it?**
   One format and one level for the whole app, changeable with a setting.

## Try it

Set LOG_LEVEL to warning in your .env, restart, and make a request. The request lines disappear. Then set it back to info.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
