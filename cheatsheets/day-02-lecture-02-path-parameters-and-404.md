# Day 2, Lecture 2: Path parameters and 404 errors

*FastAPI in 14 Days · Day 2 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Read the id from the path, convert it to an `int`, and answer 404 when there is no such project.

## Key ideas

- `@router.get("/{project_id}")` with `project_id: int`: the names must match exactly.
- The path value is converted to the declared type; `/projects/abc` is a 422 before your code runs.
- `raise HTTPException(status_code=404, detail="Project not found")` stops the function and answers 404.
- Returning an error message instead of raising still answers 200: the client thinks it worked.
- `curl -s -w '\n%{http_code}\n' URL` prints the body, then the status code on its own line.

## Commands

```bash
mkdir -p practice/day-02/02-path-parameters-and-404
python practice/day-02/02-path-parameters-and-404/example_d02_l02_01.py
python practice/day-02/02-path-parameters-and-404/example_d02_l02_02.py
python practice/day-02/02-path-parameters-and-404/name_bug.py
python practice/day-02/02-path-parameters-and-404/return_error_bug.py
python practice/day-02/02-path-parameters-and-404/exercise_1_square.py
uvicorn app.main:app --reload
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/abc
```

## Examples

### `example_d02_l02_01.py`: a path parameter is converted to its declared type

```python
# path: fastapi-in-14-days/practice/day-02/02-path-parameters-and-404/example_d02_l02_01.py
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

# A {name} in the path fills the argument name:
@app.get("/items/{item_id}")
def read_item(item_id: int) -> dict:
    """Give the id, and its type."""
    kind = type(item_id).__name__
    return {"item_id": item_id, "type": kind}

client = TestClient(app)
print(client.get("/items/3").json())
bad = client.get("/items/abc")
error = bad.json()["detail"][0]
print(bad.status_code, error["type"])
```

Output:

```text
{'item_id': 3, 'type': 'int'}
422 int_parsing
```

Three, as an int: the text from the URL was converted. And abc can't be an int, so FastAPI answers four twenty two, with the error type int parsing, before our function even runs.

### `example_d02_l02_02.py`: raising HTTPException answers with an error status

```python
# path: fastapi-in-14-days/practice/day-02/02-path-parameters-and-404/example_d02_l02_02.py
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

app = FastAPI()
items = {1: "pen"}

@app.get("/items/{item_id}")
def read_item(item_id: int) -> dict:
    """Give one item, or a 404."""

    if item_id not in items:
        # HTTPException(code, detail) becomes an error reply.
        raise HTTPException(404, "Item not found")
    return {"name": items[item_id]}

client = TestClient(app)
print(client.get("/items/1").json())
missing = client.get("/items/2")
print(missing.status_code, missing.json())
```

Output:

```text
{'name': 'pen'}
404 {'detail': 'Item not found'}
```

Four oh four, with detail item not found. raise stops the function at once, and FastAPI turns the exception into an error response.

## Workbase: what this lecture adds

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from fastapi import APIRouter, HTTPException

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
_projects: dict[int, dict] = {}

@router.get("")
def list_projects() -> list[dict]:
    """Give every project."""
    return list(_projects.values())

@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    """Give one project, or a 404."""
    project = _projects.get(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project
```

## Validate

```bash
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/projects/1
```

Expected:

```text
{"detail":"Project not found"}
404
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/projects/abc
```

Expected:

```text
422
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The function's parameter must have the same name as the path's | `422` | `def read_item(id: int) -> dict:` | `# path: fastapi-in-14-days/practice/day-02/02-path-parameters-and-404/name_bug.py`<br>`def read_item(item_id: int) -> dict:` |
| Returning an error message still answers 200 | `200` | `return {"detail": "Item not found"}` | `# path: fastapi-in-14-days/practice/day-02/02-path-parameters-and-404/return_error_bug.py`<br>`raise HTTPException(404, "Item not found")` |

## Exercise

**Square a number** (`exercise_1_square.py`)

- Given: nothing yet
- Task: add GET /square/{n} that returns n times n, then print the JSON for 4 and the status code for abc
- Expected: `{'n': 4, 'square': 16} / 422` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-02/02-path-parameters-and-404/exercise_1_square.py
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/square/{n}")
def square(n: int) -> dict:
    """Give n, and n times n."""
    return {"n": n, "square": n * n}

client = TestClient(app)
print(client.get("/square/4").json())
print(client.get("/square/abc").status_code)
```

</details>

## Recap

1. **Why does slash projects slash abc return four twenty two and not four oh four?**
   Because abc can't be converted to an int, so the request is invalid before we ever look for a project.
2. **What's the difference between returning an error and raising HTTPException?**
   Returning sends a normal two hundred response. Raising stops the function and sends the error status, so clients can trust the status code.

## Try it

Change the detail message, save, and reload slash projects slash one in the browser. Then change it back to Project not found.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
