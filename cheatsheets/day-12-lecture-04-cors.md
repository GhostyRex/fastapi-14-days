# Day 12, Lecture 4: CORS

*FastAPI in 14 Days · Day 12 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Let a browser front end on another origin call the API, and nobody else.

## Key ideas

- A browser sends a preflight (`OPTIONS`); allowed origins get `access-control-allow-origin` back.
- `app.add_middleware(CORSMiddleware, allow_origins=...)` in `add_cors`.
- `CORS_ORIGINS` is a list setting: in the environment it must be JSON, `["http://localhost:5173"]`.
- Never allow every origin on an API with real users.
- CORS is enforced by browsers; curl ignores it.

## Commands

```bash
mkdir -p practice/day-12/04-cors
python practice/day-12/04-cors/example_d12_l04_01.py
python practice/day-12/04-cors/example_d12_l04_02.py
python practice/day-12/04-cors/star_bug.py
python practice/day-12/04-cors/json_bug.py
python practice/day-12/04-cors/exercise_1_ports.py
uvicorn app.main:app
uvicorn front:app --app-dir practice/day-12/04-cors --port 3000
uvicorn app.main:app --env-file practice/day-12/04-cors/cors.env
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H 'Origin: http://localhost:3000' -H 'Access-Control-Request-Method: GET' -H 'Access-Control-Request-Headers: authorization' | grep -i access-control-allow-origin
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H 'Origin: http://evil.example' -H 'Access-Control-Request-Method: GET' | grep -i -c access-control-allow-origin
```

## Examples

### `example_d12_l04_01.py`: a preflight: allowed origins get the allow header

```python
# path: fastapi-in-14-days/practice/day-12/04-cors/example_d12_l04_01.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

app = FastAPI()

# add_middleware(M, ...) wraps the app in M.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET"],
)
client = TestClient(app)
origins = ["http://localhost:3000"]
origins += ["http://evil.example"]
ASKS = {"Access-Control-Request-Method": "GET"}
HEADER = "access-control-allow-origin"

for origin in origins:
    headers = {"Origin": origin, **ASKS}
    # client.options(...) sends a preflight: OPTIONS.
    answer = client.options(
        "/ping", headers=headers
    )
    allowed = answer.headers.get(HEADER)
    print(answer.status_code, allowed)
```

Output:

```text
200 http://localhost:3000
400 None
```

Two hundred with our origin, then four hundred with nothing. The browser reads that missing header as no, and blocks the page's request.

### `example_d12_l04_02.py`: list settings come from JSON in the environment

```python
# path: fastapi-in-14-days/practice/day-12/04-cors/example_d12_l04_02.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """The settings, with a list of origins."""
    cors_origins: list[str] = []

print(Settings().cors_origins)
ORIGINS = '["http://localhost:3000"]'
os.environ["CORS_ORIGINS"] = ORIGINS
print(Settings().cors_origins)
```

Output:

```text
[]
['http://localhost:3000']
```

An empty list, the default, then the one origin. Empty means no browser front end is allowed at all.

## Workbase: what this lecture adds

### `front.py`: a tiny front end on another origin

```python
# path: fastapi-in-14-days/practice/day-12/04-cors/front.py
from fastapi import FastAPI

# HTMLResponse sends text as a web page.
from fastapi.responses import HTMLResponse

PAGE = """<h1>Calling the API...</h1>

<script>
const box = document.querySelector("h1")
fetch("http://localhost:8000/health")
  .then((reply) => reply.json())
  .then((data) => {
    box.textContent = "API says: " + data.status
  })
  .catch(() => {
    box.textContent = "The browser blocked it"
  })

</script>"""
app = FastAPI()

@app.get("/", response_class=HTMLResponse)
def front() -> str:
    """Give the page."""
    return PAGE
```

### `cors.env`: one allowed origin, for this run

```text
# path: fastapi-in-14-days/practice/day-12/04-cors/cors.env
CORS_ORIGINS=["http://localhost:3000"]
```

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
    cors_origins: list[str] = []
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
CORS_ORIGINS=["http://localhost:3000"]
```

### `app/core/cors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/cors.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

def add_cors(
    app: FastAPI, origins: list[str]
) -> None:
    """Let these origins call from a browser."""

    if not origins:
        # No origins: no browser front end allowed.
        return
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=[
            "GET",
            "POST",
            "PATCH",
            "DELETE",
        ],
        allow_headers=[
            "Authorization",
            "Content-Type",
        ],
    )
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.core.cors import add_cors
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
add_cors(app, settings.cors_origins)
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
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H 'Origin: http://localhost:3000' -H 'Access-Control-Request-Method: GET' -H 'Access-Control-Request-Headers: authorization' | grep -i access-control-allow-origin
```

Expected:

```text
access-control-allow-origin: http://localhost:3000
```

```bash
curl -s -i -X OPTIONS http://127.0.0.1:8000/workspaces -H 'Origin: http://evil.example' -H 'Access-Control-Request-Method: GET' | grep -i -c access-control-allow-origin
```

Expected:

```text
0
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Never allow every origin on an API with real users | `True` | `allow_origins=["*"],` | `# path: fastapi-in-14-days/practice/day-12/04-cors/star_bug.py`<br>`allow_origins=["http://localhost:3000"],` |
| A list setting must be JSON | `pydantic_settings.exceptions.SettingsError: error parsing value for field "cors_origins" f` | `os.environ["CORS_ORIGINS"] = ORIGIN` | `# path: fastapi-in-14-days/practice/day-12/04-cors/json_bug.py`<br>`os.environ["CORS_ORIGINS"] = f'["{ORIGIN}"]'` |

## Exercise

**Ports** (`exercise_1_ports.py`)

- Given: an environment variable PORTS holding a JSON list
- Task: set PORTS to [8000, 8001], read it into a list[int] setting, and print it
- Expected: `[8000, 8001]` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-12/04-cors/exercise_1_ports.py
import os
from pydantic_settings import BaseSettings

os.environ["PORTS"] = "[8000, 8001]"

class Settings(BaseSettings):
    """The settings, with a list of ports."""
    ports: list[int] = []

print(Settings().ports)
```

</details>

## Recap

1. **Does CORS stop someone calling your API with curl?**
   No. Only browsers enforce it.
2. **Why is the default an empty list?**
   So no web page may call the API until you name one on purpose.
3. **What would be wrong with allowing every origin on an API with real users?**
   Any web page could call it from a logged-in user's browser.

## Try it

Add localhost five one seven three to the env file's list, and repeat the first command with that origin.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
