# Day 2, Lecture 4: Replacing and deleting, and removing repetition

*FastAPI in 14 Days · Day 2 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Replace a project with `PUT`, delete it with `DELETE` and 204, and move the repeated lookup into one helper.

## Key ideas

- `PUT` replaces the whole record with what you send; `PATCH` (Day 3) changes only the sent fields.
- `@router.delete("/{project_id}", status_code=204)` answers success with no body.
- A 204 response must not have a body: return nothing.
- The body's keys must match the model's fields; an unknown key is ignored, a missing one is a 422.
- One helper that finds the project or raises 404 replaces the same lines in every route.

## Commands

```bash
mkdir -p practice/day-02/04-replacing-deleting-and-repetition
python practice/day-02/04-replacing-deleting-and-repetition/example_d02_l04_01.py
cp practice/day-02/03-request-bodies-and-creating/alpha.json practice/day-02/04-replacing-deleting-and-repetition/
python practice/day-02/04-replacing-deleting-and-repetition/no_body_bug.py
python practice/day-02/04-replacing-deleting-and-repetition/field_bug.py
python practice/day-02/04-replacing-deleting-and-repetition/exercise_1_delete.py
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-02/04-replacing-deleting-and-repetition/alpha.json http://127.0.0.1:8000/projects
curl -s -X PUT --json @practice/day-02/04-replacing-deleting-and-repetition/alpha-v2.json http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/1
```

## Examples

### `example_d02_l04_01.py`: PUT replaces everything; DELETE answers 204 with no body

```python
# path: fastapi-in-14-days/practice/day-02/04-replacing-deleting-and-repetition/example_d02_l04_01.py
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
store = {}

class ItemIn(BaseModel):
    """What a client sends for an item."""
    name: str
    note: str | None = None

# @app.put(path) answers PUT: replace the whole thing:
@app.put("/items/{item_id}")
def replace_item(
    item_id: int, data: ItemIn
) -> dict:
    """Replace one item with the body."""
    item = {"id": item_id, **data.model_dump()}
    store[item_id] = item
    return item

# @app.delete(path, ...) answers DELETE requests:
@app.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_item(item_id: int) -> None:
    """Delete one item."""
    del store[item_id]

client = TestClient(app)
pen = {"name": "pen", "note": "blue"}
print(client.put("/items/1", json=pen).json())
pencil = {"name": "pencil"}
print(client.put("/items/1", json=pencil).json())
gone = client.delete("/items/1")
print(gone.status_code, repr(gone.content))
```

Output:

```text
{'id': 1, 'name': 'pen', 'note': 'blue'}
{'id': 1, 'name': 'pencil', 'note': None}
204 b''
```

The second put has no note, so the note is gone: None. PUT replaces the whole record, it doesn't patch it. And the delete answers two oh four with an empty body: success, nothing to say.

## Workbase: what this lecture adds

### `alpha-v2.json`: a replacement body

```json
{"name": "Alpha v2", "description": "Renamed"}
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
def list_projects() -> list[dict]:
    """Give every project."""
    return list(_projects.values())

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
curl -s -o /dev/null --json @practice/day-02/04-replacing-deleting-and-repetition/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text

```

```bash
curl -s -X PUT --json @practice/day-02/04-replacing-deleting-and-repetition/alpha-v2.json http://127.0.0.1:8000/projects/1
```

Expected:

```text
{"id":1,"name":"Alpha v2","description":"Renamed"}
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://127.0.0.1:8000/projects/1
```

Expected:

```text
204
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/1
```

Expected:

```text
404
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A 204 response must not have a body | `AssertionError: Status code 204 must not have a response body` | `def delete_item(item_id: int) -> dict:` | `# path: fastapi-in-14-days/practice/day-02/04-replacing-deleting-and-repetition/no_body_bug.py`<br>`def delete_item(item_id: int) -> None:` |
| The body's keys must match the model's fields | `{'detail': [{'type': 'missing', 'loc': ['body', 'name'], 'msg': 'Field required', 'input':` | `body = {"title": "pencil"}` | `# path: fastapi-in-14-days/practice/day-02/04-replacing-deleting-and-repetition/field_bug.py`<br>`body = {"name": "pencil"}` |

## Exercise

**Gone for good** (`exercise_1_delete.py`)

- Given: a store {1: 'pen'}
- Task: add DELETE /items/{item_id} answering 204, and GET /items/{item_id} answering 404 when missing; delete item 1, then get it, and print both status codes
- Expected: `204 / 404` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-02/04-replacing-deleting-and-repetition/exercise_1_delete.py
from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

app = FastAPI()
store = {1: "pen"}

@app.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_item(item_id: int) -> None:
    """Delete one item."""
    del store[item_id]

@app.get("/items/{item_id}")
def read_item(item_id: int) -> dict:
    """Give one item, or a 404."""

    if item_id not in store:
        raise HTTPException(404, "Item not found")
    return {"name": store[item_id]}

client = TestClient(app)
print(client.delete("/items/1").status_code)
print(client.get("/items/1").status_code)
```

</details>

## Recap

1. **What's the difference between PUT and PATCH?**
   PUT replaces the whole record with what you send. PATCH changes only the fields you send.
2. **Why does DELETE return two oh four and no body?**
   Two oh four means success with no content: there's nothing left to send back.

## Try it

Start the server, and in slash docs, call put slash projects slash nine nine nine. Read the error.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
