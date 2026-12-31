# Day 2, Lecture 5: Query parameters

*FastAPI in 14 Days · Day 2 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> A parameter that isn't in the path comes from the query string: `GET /projects?limit=2`.

## Key ideas

- `def list_projects(limit: int = 10)`: optional, with a default, converted and checked.
- `?limit=abc` is a 422; an unknown parameter such as `?limt=2` is silently ignored.
- `items[:limit]` keeps the first `limit` items; `items[limit:]` skips them.
- Quote an address with `?` in the shell: `curl -s 'http://127.0.0.1:8000/projects?limit=2'`.
- A small seed script creates three projects on the running server, so lists have something to show.

## Commands

```bash
mkdir -p practice/day-02/05-query-parameters
python practice/day-02/05-query-parameters/example_d02_l05_01.py
python practice/day-02/05-query-parameters/query_name_bug.py
python practice/day-02/05-query-parameters/slice_bug.py
python practice/day-02/05-query-parameters/exercise_1_greet.py
uvicorn app.main:app --reload
python practice/day-02/05-query-parameters/seed.py
curl -s 'http://127.0.0.1:8000/projects?limit=2'
```

## Examples

### `example_d02_l05_01.py`: a query parameter: optional, with a default, and checked

```python
# path: fastapi-in-14-days/practice/day-02/05-query-parameters/example_d02_l05_01.py
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

# An argument not in the path comes from ?name=value:
@app.get("/numbers")
def numbers(limit: int = 3) -> list[int]:
    """The first limit numbers."""
    return list(range(10))[:limit]

client = TestClient(app)
print(client.get("/numbers").json())
print(client.get("/numbers?limit=5").json())
bad = client.get("/numbers?limit=abc")
print(bad.status_code)
```

Output:

```text
[0, 1, 2]
[0, 1, 2, 3, 4]
422
```

Three numbers by default, five when we ask, and four twenty two for abc. A query parameter is converted and checked like a path parameter. The slice from the start up to limit takes the first ones.

## Workbase: what this lecture adds

### `seed.py`: creates three projects on the running server

```python
# path: fastapi-in-14-days/practice/day-02/05-query-parameters/seed.py
# httpx2.post(url, json=d) sends d as JSON to a server.
import httpx2

url = "http://127.0.0.1:8000/projects"

for name in ["A", "B", "C"]:
    httpx2.post(url, json={"name": name})

print("created 3 projects")
```

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from itertools import count
from fastapi import (
    APIRouter,
    HTTPException,
    status,
)
from pydantic import BaseModel

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
_projects: dict[int, dict] = {}
_ids = count(1)

class ProjectIn(BaseModel):
    """What a client sends for a project."""
    name: str
    description: str | None = None

def _find(project_id: int) -> dict:
    """The project with this id, or a 404."""
    project = _projects.get(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project

@router.get("")
def list_projects(limit: int = 10) -> list[dict]:
    """Give the projects, up to limit."""
    return list(_projects.values())[:limit]

@router.post(
    "", status_code=status.HTTP_201_CREATED
)

def create_project(data: ProjectIn) -> dict:
    """Store a new project, with a new id."""
    project_id = next(_ids)
    project = {
        "id": project_id,
        **data.model_dump(),
    }
    _projects[project_id] = project
    return project

@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    """Give one project, or a 404."""
    return _find(project_id)

@router.put("/{project_id}")
def replace_project(
    project_id: int, data: ProjectIn
) -> dict:
    """Replace a project with the body."""
    _find(project_id)
    project = {
        "id": project_id,
        **data.model_dump(),
    }
    _projects[project_id] = project
    return project

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_project(project_id: int) -> None:
    """Delete a project."""
    _find(project_id)
    del _projects[project_id]
```

## Validate

```bash
python practice/day-02/05-query-parameters/seed.py
```

Expected:

```text
created 3 projects
```

```bash
curl -s 'http://127.0.0.1:8000/projects?limit=2'
```

Expected:

```text
[{"id":1,"name":"A","description":null},{"id":2,"name":"B","description":null}]
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| An unknown query parameter is ignored, silently | `[0, 1, 2]` | `print(client.get("/numbers?max=2").json())` | `# path: fastapi-in-14-days/practice/day-02/05-query-parameters/query_name_bug.py`<br>`print(client.get("/numbers?limit=2").json())` |
| [limit:] skips the first items; [:limit] keeps them | `[2, 3, 4, 5, 6, 7, 8, 9]` | `return list(range(10))[limit:]` | `# path: fastapi-in-14-days/practice/day-02/05-query-parameters/slice_bug.py`<br>`return list(range(10))[:limit]` |

## Exercise

**Hello, someone** (`exercise_1_greet.py`)

- Given: nothing yet
- Task: add GET /greet with a query parameter name, World by default, returning a message; print the message with no query, then with name=Ada
- Expected: `Hello, World / Hello, Ada` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-02/05-query-parameters/exercise_1_greet.py
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/greet")
def greet(name: str = "World") -> dict:
    """Greet name, or the World."""
    return {"message": f"Hello, {name}"}

client = TestClient(app)
print(client.get("/greet").json()["message"])
ada = client.get("/greet?name=Ada").json()
print(ada["message"])
```

</details>

## Recap

1. **How does FastAPI know limit is a query parameter and project id is a path parameter?**
   project id appears in the path, in curly braces. limit doesn't, so it comes from the query.
2. **What happens if someone calls slash projects question mark limit equals abc?**
   Four twenty two: abc can't be converted to an int.

## Try it

Run the seed script on a running server. Then, in the browser, open plain slash projects, and slash projects question mark limit equals abc.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
