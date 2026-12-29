# Day 2, Lecture 1: Routers and your first list endpoint

*FastAPI in 14 Days · Day 2 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Give each area of the API its own router, and answer `GET /projects` from an in-memory store.

## Key ideas

- `router = APIRouter(prefix="/projects", tags=["projects"])` groups routes; `@router.get("")` is `GET /projects`.
- `app.include_router(projects.router)` connects it. A router that is never included answers nothing: 404.
- A prefix must start with `/`: `prefix="projects"` stops the app with an error.
- Until Day 4 the data lives in a dictionary keyed by id, so it is lost on every restart.
- A route returns plain Python (a list of dictionaries); FastAPI turns it into JSON.

## Commands

```bash
mkdir -p practice/day-02/01-routers-and-the-first-list
python practice/day-02/01-routers-and-the-first-list/example_d02_l01_01.py
python practice/day-02/01-routers-and-the-first-list/example_d02_l01_02.py
python practice/day-02/01-routers-and-the-first-list/include_bug.py
python practice/day-02/01-routers-and-the-first-list/prefix_bug.py
python practice/day-02/01-routers-and-the-first-list/exercise_1_router.py
uvicorn app.main:app --reload
curl -s http://127.0.0.1:8000/projects
```

## Examples

### `example_d02_l01_01.py`: a router with a prefix, included in an app

```python
# path: fastapi-in-14-days/practice/day-02/01-routers-and-the-first-list/example_d02_l01_01.py
from fastapi import APIRouter, FastAPI

# TestClient(app) sends requests to app, no server needed.
from fastapi.testclient import TestClient

# APIRouter(prefix=p) groups routes that all start with p.
router = APIRouter(
    prefix="/notes", tags=["notes"]
)

# @router.get(path) adds a GET route to the router:
@router.get("")
def list_notes() -> list[str]:
    """Give every note."""
    return ["first", "second"]

app = FastAPI()

# app.include_router(r) adds r's routes to the app.
app.include_router(router)
client = TestClient(app)
response = client.get("/notes")

# response.json() reads the response body as JSON.
print(response.status_code, response.json())
print(list(app.openapi()["paths"]))
```

Output:

```text
200 ['first', 'second']
['/notes']
```

Two hundred and the list, then one documented path: slash notes. The prefix plus the route's own empty path. The tag groups the route under a notes heading in the docs.

### `example_d02_l01_02.py`: an in-memory store: a dictionary keyed by id

```python
# path: fastapi-in-14-days/practice/day-02/01-routers-and-the-first-list/example_d02_l01_02.py
projects: dict[int, dict] = {}
projects[1] = {"id": 1, "name": "Alpha"}
projects[2] = {"id": 2, "name": "Beta"}
print(list(projects.values()))
print(projects.get(2))
print(projects.get(9))
```

Output:

```text
[{'id': 1, 'name': 'Alpha'}, {'id': 2, 'name': 'Beta'}]
{'id': 2, 'name': 'Beta'}
None
```

The list of both projects, then Beta, then None: get returns None when the key is missing, instead of raising. That None is how we'll spot a missing project in the next lecture.

## Workbase: what this lecture adds

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from fastapi import APIRouter

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
_projects: dict[int, dict] = {}

@router.get("")
def list_projects() -> list[dict]:
    """Give every project."""
    return list(_projects.values())
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.routers import projects

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
app.include_router(projects.router)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s http://127.0.0.1:8000/projects
```

Expected:

```text
[]
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A router does nothing until the app includes it | `404` |  | `# path: fastapi-in-14-days/practice/day-02/01-routers-and-the-first-list/include_bug.py`<br>`app.include_router(router)` |
| A router's prefix must start with a slash | `AssertionError: A path prefix must start with '/'` | `router = APIRouter(prefix="notes")` | `# path: fastapi-in-14-days/practice/day-02/01-routers-and-the-first-list/prefix_bug.py`<br>`router = APIRouter(prefix="/notes")` |

## Exercise

**A tasks router** (`exercise_1_router.py`)

- Given: nothing yet
- Task: make a router with the prefix /tasks and one GET route returning an empty list, include it, and print the status code and JSON of GET /tasks
- Expected: `200 []` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-02/01-routers-and-the-first-list/exercise_1_router.py
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

router = APIRouter(prefix="/tasks")

@router.get("")
def list_tasks() -> list[dict]:
    """Give every task."""
    return []

app = FastAPI()
app.include_router(router)
response = TestClient(app).get("/tasks")
print(response.status_code, response.json())
```

</details>

## Recap

1. **What does prefix slash projects save you from repeating?**
   Writing slash projects in front of every route in the router.
2. **Why use a router instead of putting every route in main.py?**
   Each area of the API gets its own file, so main.py stays short, and related routes stay together.

## Try it

Change the router's tags to Projects with a capital P, and see how the heading in slash docs changes. Then change it back.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
