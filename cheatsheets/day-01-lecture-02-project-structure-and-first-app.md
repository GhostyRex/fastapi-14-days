# Day 1, Lecture 2: Project structure and your first app

*FastAPI in 14 Days · Day 1 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Lay out the project's packages and write the first app: one `FastAPI` object and one route.

## Key ideas

- `mkdir -p app/core app/models app/schemas app/routers tests`, then an empty `__init__.py` in each `app` folder.
- `__init__.py` makes a folder a package, importable by a dotted name such as `app.core`.
- A decorator registers a function: `@app.get("/health")` connects GET /health to the function below it.
- Every app gets `/openapi.json`, `/docs` and `/redoc` for free.
- A path must start with `/`: `@app.get("health")` gives no error, but no request can reach it.
- A route that forgets `return` answers `null`.

## Commands

```bash
mkdir -p practice/day-01/02-project-structure-and-first-app
mkdir -p app/core app/models app/schemas app/routers tests
touch app/__init__.py app/core/__init__.py app/models/__init__.py app/schemas/__init__.py app/routers/__init__.py
python -c 'import app.core, app.routers; print(app.core.__name__, app.routers.__name__)'
python practice/day-01/02-project-structure-and-first-app/example_d01_l02_01.py
python practice/day-01/02-project-structure-and-first-app/example_d01_l02_02.py
python practice/day-01/02-project-structure-and-first-app/path_bug.py
python practice/day-01/02-project-structure-and-first-app/return_bug.py
python practice/day-01/02-project-structure-and-first-app/exercise_1_routes.py
python -c 'from app.main import app; print(app.title)'
python -c 'from app.main import health; print(health())'
```

## Examples

### `example_d01_l02_01.py`: a decorator that registers a function under a path

```python
# path: fastapi-in-14-days/practice/day-01/02-project-structure-and-first-app/example_d01_l02_01.py
routes = {}

def get(path):
    """A decorator that registers under path."""

    def register(func):
        """Store func; hand it back."""
        routes[path] = func
        return func
    return register

# @name(arg) above a def runs name(arg) on the def:
@get("/health")
def health():
    """Say the service is up."""
    return {"status": "ok"}

print(list(routes))
print(routes["/health"]())
```

Output:

```text
['/health']
{'status': 'ok'}
```

The list holds one path, /health, and calling what's stored there gives status ok. That's what a FastAPI decorator does: app.get with the path /health connects that path to the function that answers it.

### `example_d01_l02_02.py`: a FastAPI app and its routes

```python
# path: fastapi-in-14-days/practice/day-01/02-project-structure-and-first-app/example_d01_l02_02.py
from fastapi import FastAPI

# FastAPI(title=...) makes a web app with that name.
app = FastAPI(title="Demo")

# @app.get(path) makes the function answer GET path:
@app.get("/ping")
def ping() -> dict[str, bool]:
    """Answer with pong."""
    return {"pong": True}

print(app.title)

# app.routes lists every route the app knows.
print([r.path for r in app.routes])
print(ping())
```

Output:

```text
Demo
['/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc', '/ping']
{'pong': True}
```

Demo, then five paths. Ours, /ping, is last. The four before it came free: openapi.json, docs, a helper for docs, and ReDoc. FastAPI writes documentation for every app. We'll open it in the next lecture. And ping is still a plain function: call it, and you get its dictionary.

## Workbase: what this lecture adds

### `app/main.py`: the app, with the first route: GET /health

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI

app = FastAPI(title="Workbase API")

@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
python -c 'from app.main import app; print(app.title)'
```

Expected:

```text
Workbase API
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A route path must start with a slash | `health` | `@app.get("health")` | `# path: fastapi-in-14-days/practice/day-01/02-project-structure-and-first-app/path_bug.py`<br>`@app.get("/health")` |
| Without return, a function gives back None | `/health None` | `{"status": "ok"}` | `# path: fastapi-in-14-days/practice/day-01/02-project-structure-and-first-app/return_bug.py`<br>`return {"status": "ok"}` |

## Exercise

**Add two routes** (`exercise_1_routes.py`)

- Given: an app titled Practice
- Task: add GET /ping and GET /version, then print the title and the last two paths
- Expected: `Practice / ['/ping', '/version']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-01/02-project-structure-and-first-app/exercise_1_routes.py
from fastapi import FastAPI

app = FastAPI(title="Practice")

@app.get("/ping")
def ping():
    """Answer with pong."""
    return {"pong": True}

@app.get("/version")
def version():
    """Give the version."""
    return {"version": "1.0"}

print(app.title)
paths = [r.path for r in app.routes]
print(paths[-2:])
```

</details>

## Recap

1. **What does the decorator app.get, with the path /health, connect?**
   The path /health, with the get method, to the function below it, which answers those requests.
2. **Why does each folder under app contain a __init__.py?**
   It makes the folder a package, so the code can import it by a dotted name, like app dot core.

## Try it

Change the returned text from ok to up, and call the function directly.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
