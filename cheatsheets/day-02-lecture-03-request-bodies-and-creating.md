# Day 2, Lecture 3: Request bodies and creating projects

*FastAPI in 14 Days · Day 2 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Accept a JSON body checked by a pydantic model, and create projects with `POST /projects`, answering 201.

## Key ideas

- `class ProjectCreate(BaseModel): name: str` describes the body; a parameter of that type reads it.
- pydantic checks the body against the fields; a missing `name` is a 422 that names the field.
- `@router.post("", status_code=201)`: a route answers 200 unless you choose another code.
- A model is not a dictionary: read `data.name`, and turn it into one with `data.model_dump()`.
- `curl -s -X POST URL -H 'Content-Type: application/json' -d @file.json` sends a file as the body.

## Commands

```bash
mkdir -p practice/day-02/03-request-bodies-and-creating
python practice/day-02/03-request-bodies-and-creating/example_d02_l03_01.py
python practice/day-02/03-request-bodies-and-creating/example_d02_l03_02.py
python practice/day-02/03-request-bodies-and-creating/status_bug.py
python practice/day-02/03-request-bodies-and-creating/subscript_bug.py
python practice/day-02/03-request-bodies-and-creating/exercise_1_create.py
uvicorn app.main:app --reload
curl -s -w '\n%{http_code}\n' --json @practice/day-02/03-request-bodies-and-creating/alpha.json http://127.0.0.1:8000/projects
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-02/03-request-bodies-and-creating/empty.json http://127.0.0.1:8000/projects
curl -s http://127.0.0.1:8000/projects
```

## Examples

### `example_d02_l03_01.py`: a pydantic model checks data against its fields

```python
# path: fastapi-in-14-days/practice/day-02/03-request-bodies-and-creating/example_d02_l03_01.py
# BaseModel checks each field's value against its type.
from pydantic import BaseModel, ValidationError

class ProjectIn(BaseModel):
    """What a client sends to create a project."""
    name: str
    description: str | None = None

project = ProjectIn(name="Alpha")

# m.model_dump() gives the fields as a dictionary.
print(project.model_dump())

try:
    ProjectIn(description="no name")

# ValidationError lists every field that failed:
except ValidationError as error:
    first = error.errors()[0]
    print(error.error_count(), first["type"])
    print(first["loc"])
```

Output:

```text
{'name': 'Alpha', 'description': None}
1 missing
('name',)
```

Alpha with description None, then one error: missing, at name. FastAPI uses exactly this check on every request body, and turns the errors into a four twenty two.

### `example_d02_l03_02.py`: a POST body, a 201 and new ids

```python
# path: fastapi-in-14-days/practice/day-02/03-request-bodies-and-creating/example_d02_l03_02.py
# count(1) gives 1, 2, 3, ... one each time next() is called.
from itertools import count
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
ids = count(1)

class NoteIn(BaseModel):
    """What a client sends to create a note."""
    text: str

# @app.post(path, status_code=c) answers POSTs with c:
@app.post(
    "/notes", status_code=status.HTTP_201_CREATED
)

def create_note(data: NoteIn) -> dict:
    """Store a note; give it back with its id."""
    # {"id": 1, **d} copies d's keys and values in.
    return {"id": next(ids), **data.model_dump()}

client = TestClient(app)

# client.post(path, json=d) sends d as the JSON body.
first = client.post("/notes", json={"text": "hi"})
print(first.status_code, first.json())
again = client.post("/notes", json={"text": "ok"})
print(again.json())
print(client.post("/notes", json={}).status_code)
```

Output:

```text
201 {'id': 1, 'text': 'hi'}
{'id': 2, 'text': 'ok'}
422
```

Two oh one with id one, then id two, then four twenty two for the empty body. The two stars unpack the dictionary, so the id and the fields end up side by side.

## Workbase: what this lecture adds

### `alpha.json`: a request body: a project called Alpha

```json
{"name": "Alpha"}
```

### `empty.json`: an empty request body

```json
{}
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
curl -s -w '\n%{http_code}\n' --json @practice/day-02/03-request-bodies-and-creating/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text
{"id":1,"name":"Alpha","description":null}
201
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-02/03-request-bodies-and-creating/empty.json http://127.0.0.1:8000/projects
```

Expected:

```text
422
```

```bash
curl -s http://127.0.0.1:8000/projects
```

Expected:

```text
[{"id":1,"name":"Alpha","description":null}]
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A route answers 200 unless you choose another code | `200` | `@app.post("/notes")` | `# path: fastapi-in-14-days/practice/day-02/03-request-bodies-and-creating/status_bug.py`<br>`@app.post("/notes", status_code=201)` |
| A model is not a dictionary: read fields with a dot | `TypeError: 'NoteIn' object is not subscriptable` | `print(note["text"])` | `# path: fastapi-in-14-days/practice/day-02/03-request-bodies-and-creating/subscript_bug.py`<br>`print(note.text)` |

## Exercise

**A word counter** (`exercise_1_create.py`)

- Given: nothing yet
- Task: add POST /words with a body text: str that answers 201 and the number of words, then print the status code and the JSON
- Expected: `201 {'words': 3}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-02/03-request-bodies-and-creating/exercise_1_create.py
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class TextIn(BaseModel):
    """The text to count."""
    text: str

@app.post(
    "/words", status_code=status.HTTP_201_CREATED
)

def count_words(data: TextIn) -> dict:
    """Count the words in the text."""
    return {"words": len(data.text.split())}

response = TestClient(app).post(
    "/words", json={"text": "one two three"}
)
print(response.status_code, response.json())
```

</details>

## Recap

1. **Why does a successful POST return two oh one and not two hundred?**
   Two oh one means created: it tells the client that a new resource now exists.
2. **What happens when the body is missing name, and who produced that error?**
   FastAPI answers four twenty two. pydantic found the missing field while checking the body against ProjectIn, before our function ran.

## Try it

Start the server, open slash docs, and use Try it out on post slash projects. This time, change the example to a name and a description of your own.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
