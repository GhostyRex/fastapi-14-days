# Day 3, Lecture 2: Field constraints, enums and query limits

*FastAPI in 14 Days · Day 3 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Declare the rules on the fields: lengths and ranges with `Field`, fixed choices with a `StrEnum`, query limits with `Query`.

## Key ideas

- `name: str = Field(min_length=1, max_length=100)`: pydantic writes the error messages for you.
- `class ProjectStatus(StrEnum)` allows only its listed values, exactly as clients must send them.
- `status: ProjectStatus = ProjectStatus.active` gives the field a default.
- `limit: Annotated[int, Query(ge=1, le=100)] = 10`: `ge` is the minimum, `le` the maximum.
- A request that breaks a rule is a 422, and the answer says which field and why.

## Commands

```bash
mkdir -p practice/day-03/02-constraints-enums-and-limits
python practice/day-03/02-constraints-enums-and-limits/example_d03_l02_01.py
python practice/day-03/02-constraints-enums-and-limits/example_d03_l02_02.py
python practice/day-03/02-constraints-enums-and-limits/example_d03_l02_03.py
python practice/day-03/02-constraints-enums-and-limits/enum_bug.py
python practice/day-03/02-constraints-enums-and-limits/range_bug.py
python practice/day-03/02-constraints-enums-and-limits/exercise_1_rules.py
uvicorn app.main:app --reload
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-03/02-constraints-enums-and-limits/short.json http://127.0.0.1:8000/projects
curl -s --json @practice/day-03/02-constraints-enums-and-limits/short.json http://127.0.0.1:8000/projects | grep -o 'String should have at least 3 characters'
curl -s --json @practice/day-03/02-constraints-enums-and-limits/bad-status.json http://127.0.0.1:8000/projects | grep -o 'Input should be .active. or .archived.'
curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8000/projects?limit=0'
curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8000/projects?limit=101'
curl -s -w '\n%{http_code}\n' --json @practice/day-03/02-constraints-enums-and-limits/alpha.json http://127.0.0.1:8000/projects
```

## Examples

### `example_d03_l02_01.py`: Field adds rules: lengths, ranges and more

```python
# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/example_d03_l02_01.py
from pydantic import BaseModel, Field
from pydantic import ValidationError

# Field(min_length=..., max_length=...) adds rules:
class ProjectCreate(BaseModel):
    """What a client sends to create a project."""
    name: str = Field(
        min_length=3, max_length=100
    )

print(ProjectCreate(name="Alpha").name)

try:
    ProjectCreate(name="ab")
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

Output:

```text
Alpha
String should have at least 3 characters
```

Alpha, then the message: string should have at least three characters. We never wrote that sentence. pydantic did, from the rule.

### `example_d03_l02_02.py`: a StrEnum allows only its listed values

```python
# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/example_d03_l02_02.py
# StrEnum: a class whose values are the only strings allowed.
from enum import StrEnum
from pydantic import BaseModel, ValidationError

class Status(StrEnum):
    """The allowed statuses."""
    active = "active"
    archived = "archived"

class Project(BaseModel):
    """A project with a status."""
    status: Status = Status.active

print(Project().status)
print(Project(status="archived").status)

try:
    Project(status="done")
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

Output:

```text
active
archived
Input should be 'active' or 'archived'
```

active, archived, and then: input should be active or archived. The enum lists exactly what clients may send, and the docs show the list too.

### `example_d03_l02_03.py`: Query(ge, le) limits a query parameter

```python
# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/example_d03_l02_03.py
# Annotated[int, rules] is an int, with rules attached.
from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

app = FastAPI()

# Query(ge=a, le=b) allows a to b, both included.
Limit = Annotated[int, Query(ge=1, le=5)]

@app.get("/numbers")
def numbers(limit: Limit = 3) -> list[int]:
    """The first limit numbers."""
    return list(range(10))[:limit]

client = TestClient(app)

for limit in [2, 0, 6]:
    r = client.get(f"/numbers?limit={limit}")
    print(limit, r.status_code)
```

Output:

```text
2 200
0 422
6 422
```

Two hundred for two, then four twenty two for zero and for six. Bad values never reach the function.

## Workbase: what this lecture adds

### `short.json`: a project name that breaks the rule

```json
{"name": "ab"}
```

### `bad-status.json`: a status that is not allowed

```json
{"name": "Alpha", "status": "done"}
```

### `alpha.json`: a valid project

```json
{"name": "Alpha"}
```

### `app/schemas/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/project.py
from enum import StrEnum
from pydantic import BaseModel, Field

class ProjectStatus(StrEnum):
    """The statuses a project can have."""
    active = "active"
    archived = "archived"

class ProjectCreate(BaseModel):
    """What a client sends to create a project."""
    name: str = Field(
        min_length=3, max_length=100
    )
    description: str | None = Field(
        default=None, max_length=500
    )
    status: ProjectStatus = ProjectStatus.active

class ProjectUpdate(BaseModel):
    """What a client may change in a project."""
    name: str | None = Field(
        default=None, min_length=3, max_length=100
    )
    description: str | None = Field(
        default=None, max_length=500
    )
    status: ProjectStatus | None = None

class ProjectRead(BaseModel):
    """What a client sees of a project."""
    id: int
    name: str
    description: str | None = None
    status: ProjectStatus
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

@router.get("")
def list_projects(
    limit: Limit = 10,
) -> list[dict]:
    """Give the projects, up to limit."""
    return list(_projects.values())[:limit]

@router.post(
    "", status_code=status.HTTP_201_CREATED
)

def create_project(data: ProjectCreate) -> dict:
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
    project_id: int, data: ProjectCreate
) -> dict:
    """Replace a project with the body."""
    project = {
        **_find(project_id),
        **data.model_dump(),
    }
    _projects[project_id] = project
    return project

@router.patch("/{project_id}")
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
curl -s -o /dev/null -w '%{http_code}\n' --json @practice/day-03/02-constraints-enums-and-limits/short.json http://127.0.0.1:8000/projects
```

Expected:

```text
422
```

```bash
curl -s --json @practice/day-03/02-constraints-enums-and-limits/short.json http://127.0.0.1:8000/projects | grep -o 'String should have at least 3 characters'
```

Expected:

```text
String should have at least 3 characters
```

```bash
curl -s --json @practice/day-03/02-constraints-enums-and-limits/bad-status.json http://127.0.0.1:8000/projects | grep -o 'Input should be .active. or .archived.'
```

Expected:

```text
Input should be 'active' or 'archived'
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8000/projects?limit=0'
```

Expected:

```text
422
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8000/projects?limit=101'
```

Expected:

```text
422
```

```bash
curl -s -w '\n%{http_code}\n' --json @practice/day-03/02-constraints-enums-and-limits/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text
{"id":1,"name":"Alpha","description":null,"status":"active"}
201
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The enum's values are exactly what clients must send | `    For further information visit https://errors.pydantic.dev/2.14/v/enum` | `active = "Active"`<br>`archived = "Archived"` | `# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/enum_bug.py`<br>`active = "active"`<br>`archived = "archived"` |
| Ge is the minimum and le the maximum | `422` | `Limit = Annotated[int, Query(ge=5, le=1)]` | `# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/range_bug.py`<br>`Limit = Annotated[int, Query(ge=1, le=5)]` |

## Exercise

**A rated review** (`exercise_1_rules.py`)

- Given: nothing yet
- Task: make a model Review with text of at least 5 characters and stars from 1 to 5, then print how many errors Review(text='ok', stars=9) has
- Expected: `2` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-03/02-constraints-enums-and-limits/exercise_1_rules.py
from pydantic import BaseModel, Field
from pydantic import ValidationError

class Review(BaseModel):
    """A review: text and stars."""
    text: str = Field(min_length=5)
    stars: int = Field(ge=1, le=5)

try:
    Review(text="ok", stars=9)
except ValidationError as error:
    print(error.error_count())
```

</details>

## Recap

1. **Where did the error messages come from? Did you write them?**
   pydantic wrote them, from the rules we declared: the lengths, the enum, and the query range.
2. **What does the status field do when the client leaves it out?**
   It takes its default, active.

## Try it

Start the server, open slash docs, open post slash projects, click Schema, and find your rules. pydantic put them in the docs for free.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
