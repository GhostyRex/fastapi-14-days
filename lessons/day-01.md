# Day 1: Setup, structure and configuration

**Today's working output:** a FastAPI app running with `/health` and `/docs`, configured from environment settings.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`.**

---

## Lecture 1: Virtual environment and dependencies (about 12 min)

You create an isolated Python environment and install FastAPI.

Create `requirements.txt` with exactly this content:

```
fastapi==0.166.0
uvicorn[standard]==0.56.0
pydantic-settings==2.16.4
```

Then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If pip prints `A new release of pip is available`, you can ignore it for now.

**Validate**
```bash
python -c "import fastapi; print(fastapi.__version__)"
```
Expected: `0.166.0`. Also run `which python`. The path must end in `.venv/bin/python`.

**Recap**
1. Why do we use a virtual environment instead of installing packages globally?
2. Why does `requirements.txt` pin exact versions?

**Try it:** run `pip list` and find `pydantic` and `starlette`. FastAPI installed them for you.

---

## Lecture 2: Project structure and your first app (about 15 min)

You create the folder layout and a minimal app with one route.

```bash
mkdir -p app/core app/models app/schemas app/routers tests
touch app/__init__.py app/core/__init__.py app/models/__init__.py app/schemas/__init__.py app/routers/__init__.py
```

Create `app/main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="Workbase API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate**
```bash
python -c "from app.main import app; print(app.title)"
```
Expected: `Workbase API`.

**Recap**
1. What does `@app.get("/health")` connect?
2. Why does each folder under `app/` contain an `__init__.py`?

**Try it:** change the returned text from `ok` to `up`, run the validate command again, then change it back.

---

## Lecture 3: Running the server and the automatic docs (about 15 min)

You start the app with Uvicorn and explore Swagger UI.

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` in your browser, expand `GET /health` and click Try it out, then Execute. Also open `/redoc`.

Opening the bare address `http://127.0.0.1:8000/` shows `{"detail":"Not Found"}`. That is correct: we only defined `/health`. Your terminal may also log a few 404 lines for `/favicon.ico`. Ignore them.

**Validate** (in a second terminal, with the server still running)
```bash
curl -s http://127.0.0.1:8000/health
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/docs
```
Expected: `{"status":"ok"}` and then `200`.

**Recap**
1. What does `app.main:app` mean in the Uvicorn command?
2. What does `--reload` do, and when would you not use it?

**Try it:** with `--reload` running, edit the `/health` response and watch the server restart on its own.

---

## Lecture 4: Configuration with settings (about 15 min)

You stop hard-coding values. The app name and version now come from settings that can be overridden by environment variables.

Create `app/core/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
```

Update `app/main.py`:

```python
from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(title=settings.app_name, version=settings.app_version)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Create `.env.example` and copy it to `.env`:

```
APP_NAME=Workbase API
APP_VERSION=0.1.0
```

```bash
cp .env.example .env
```

`.env.example` is committed. `.env` is ignored by Git, because real projects keep secrets in it.

**Validate**
```bash
APP_NAME="Test API" uvicorn app.main:app --port 8001
```
In a second terminal:
```bash
curl -s http://127.0.0.1:8001/openapi.json | python -c "import sys,json; print(json.load(sys.stdin)['info']['title'])"
```
Expected: `Test API`. Stop the server, start it again without the override, and the title is `Workbase API` again.

**Recap**
1. Which wins when a value is in both `.env` and the shell environment?
2. Why is `.env.example` committed but `.env` is not?

**Try it:** change `APP_VERSION` in `.env`, restart the server and find the new version at the top of `/docs`.

---

## Daily exercise

Add an `APP_NAME` value to the `/health` response, read from settings.

## Daily challenge

Add `GET /version` that returns a version string read from settings.

## Done when

- `GET /health` returns `{"status": "ok"}` (or includes `app_name` if you did the exercise)
- `/docs` loads
- No setting is hard-coded in `app/main.py`
- Your work is committed. Run `scripts/student-finish-day.sh 1`.
