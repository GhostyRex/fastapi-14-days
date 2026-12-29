# Day 3, Lecture 3: Response models and hiding internal data

*FastAPI in 14 Days · Day 3 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> `response_model` decides what the client receives, so internal fields can't leak.

## Key ideas

- `@router.get("/{project_id}", response_model=ProjectRead)` converts the return value and drops every key the model doesn't have.
- Without a response model, everything you return is sent, internal fields included.
- A list endpoint needs `response_model=list[ProjectRead]`.
- Declaring what you return is safer than remembering what to hide: a new internal field is hidden automatically.
- The response model also documents the answer's shape on `/docs`.

## Commands

```bash
mkdir -p practice/day-03/03-response-models
python practice/day-03/03-response-models/example_d03_l03_01.py
python practice/day-03/03-response-models/leak_bug.py
python practice/day-03/03-response-models/list_model_bug.py
python practice/day-03/03-response-models/exercise_1_filter.py
uvicorn app.main:app --reload
curl -s --json @practice/day-03/03-response-models/alpha.json http://127.0.0.1:8000/projects
curl -s http://127.0.0.1:8000/projects
```

## Examples

### `example_d03_l03_01.py`: response_model filters what the client receives

```python
# path: fastapi-in-14-days/practice/day-03/03-response-models/example_d03_l03_01.py
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

class UserRead(BaseModel):
    """What a client may see of a user."""
    id: int
    name: str

app = FastAPI()

# response_model=M: the response is shaped by M:
@app.get("/user", response_model=UserRead)
def user() -> dict:
    """Give a user, with a secret in it."""
    row = {"id": 1, "name": "Ada"}
    row["password"] = "secret"
    return row

print(TestClient(app).get("/user").json())
```

Output:

```text
{'id': 1, 'name': 'Ada'}
```

Only id and name. The password was in the dictionary, but it isn't in UserRead, so FastAPI left it out. The response model is a filter on the way out.

## Workbase: what this lecture adds

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from itertools import count
from typing import Annotated
from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    status,
)
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
)

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
_projects: dict[int, dict] = {}
_ids = count(1)
Limit = Annotated[int, Query(ge=1, le=100)]


def _find(project_id: int) -> dict:
    """The project with this id, or a 404."""
    project = _projects.get(project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project

@router.get("", response_model=list[ProjectRead])

def list_projects(
    limit: Limit = 10,
) -> list[dict]:
    """Give the projects, up to limit."""
    return list(_projects.values())[:limit]

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProjectRead,
)

def create_project(data: ProjectCreate) -> dict:
    """Store a new project, with a new id."""
    project_id = next(_ids)
    project = {
        "id": project_id,
        "internal_note": "created via api",
        **data.model_dump(),
    }
    _projects[project_id] = project
    return project

@router.get(
    "/{project_id}", response_model=ProjectRead
)

def get_project(project_id: int) -> dict:
    """Give one project, or a 404."""
    return _find(project_id)

@router.put(
    "/{project_id}", response_model=ProjectRead
)

def replace_project(
    project_id: int, data: ProjectCreate
) -> dict:
    """Replace a project with the body."""
    project = {
        **_find(project_id),
        **data.model_dump(),
    }
    _projects[project_id] = project
    return project

@router.patch(
    "/{project_id}", response_model=ProjectRead
)
def update_project(
    project_id: int, data: ProjectUpdate
) -> dict:
    """Change only the fields that were sent."""
    project = _find(project_id)
    project.update(
        data.model_dump(exclude_unset=True)
    )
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
curl -s --json @practice/day-03/03-response-models/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text
{"id":1,"name":"Alpha","description":null,"status":"active"}
```

```bash
curl -s http://127.0.0.1:8000/projects
```

Expected:

```text
[{"id":1,"name":"Alpha","description":null,"status":"active"}]
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without a response model, everything you return is sent | `['id', 'name', 'password']` | `@app.get("/user")` | `# path: fastapi-in-14-days/practice/day-03/03-response-models/leak_bug.py`<br>`@app.get("/user", response_model=UserRead)` |
| A list endpoint needs list[...] as its response model | `    GET /users` | `@app.get("/users", response_model=UserRead)` | `# path: fastapi-in-14-days/practice/day-03/03-response-models/list_model_bug.py`<br>`@app.get("/users", response_model=list[UserRead])` |

## Exercise

**Public profile** (`exercise_1_filter.py`)

- Given: a function returning {'id': 7, 'email': 'ada@example.com', 'name': 'Ada'}
- Task: serve it at GET /profile with a response model that has only id and name, and print the JSON
- Expected: `{'id': 7, 'name': 'Ada'}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-03/03-response-models/exercise_1_filter.py
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

class PublicProfile(BaseModel):
    """What anyone may see of a profile."""
    id: int
    name: str

app = FastAPI()

@app.get(
    "/profile", response_model=PublicProfile
)

def profile() -> dict:
    """Give a profile, with an email in it."""
    row = {"id": 7, "name": "Ada"}
    row["email"] = "ada@example.com"
    return row

print(TestClient(app).get("/profile").json())
```

</details>

## Recap

1. **What does response model do to the dictionary your function returns?**
   It converts it to the model, and drops every key the model doesn't have.
2. **Why is it safer to declare what you return than to rely on remembering what to hide?**
   Because a new internal field is hidden automatically. You can't forget it.

## Try it

Remove response model ProjectRead from the post route, save, create a project, and watch the internal note leak. Then put it back.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
