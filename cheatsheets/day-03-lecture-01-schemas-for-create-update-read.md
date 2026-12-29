# Day 3, Lecture 1: Separate schemas for create, update and read

*FastAPI in 14 Days · Day 3 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Use one schema per job: `ProjectCreate`, `ProjectUpdate` and `ProjectRead`, and a `PATCH` that changes only the fields sent.

## Key ideas

- Every field of an update schema needs a default, so a client can send any one of them.
- `data.model_dump(exclude_unset=True)` keeps only the fields the client actually sent.
- `{**stored, **changes}` merges two dictionaries: the later keys win.
- Without `exclude_unset`, every unsent field overwrites the stored value with `None`.
- `@router.patch("/{project_id}")` and `curl -X PATCH` change part of a record.

## Commands

```bash
mkdir -p practice/day-03/01-schemas-for-create-update-read
python practice/day-03/01-schemas-for-create-update-read/example_d03_l01_01.py
python practice/day-03/01-schemas-for-create-update-read/example_d03_l01_02.py
python practice/day-03/01-schemas-for-create-update-read/unset_bug.py
python practice/day-03/01-schemas-for-create-update-read/optional_bug.py
python practice/day-03/01-schemas-for-create-update-read/exercise_1_patch.py
uvicorn app.main:app --reload
curl -s -o /dev/null --json @practice/day-03/01-schemas-for-create-update-read/alpha.json http://127.0.0.1:8000/projects
curl -s -X PATCH --json @practice/day-03/01-schemas-for-create-update-read/update.json http://127.0.0.1:8000/projects/1
```

## Examples

### `example_d03_l01_01.py`: exclude_unset keeps only the fields that were sent

```python
# path: fastapi-in-14-days/practice/day-03/01-schemas-for-create-update-read/example_d03_l01_01.py
from pydantic import BaseModel

class ProjectUpdate(BaseModel):
    """What a client may change in a project."""
    name: str | None = None
    description: str | None = None

update = ProjectUpdate(description="Updated")
print(update.model_dump())

# exclude_unset=True keeps only the fields that were sent.
print(update.model_dump(exclude_unset=True))
```

Output:

```text
{'name': None, 'description': 'Updated'}
{'description': 'Updated'}
```

First, name None and the description. Then only the description. Without exclude unset, an update would overwrite the name with None.

### `example_d03_l01_02.py`: merging dictionaries: the later keys win

```python
# path: fastapi-in-14-days/practice/day-03/01-schemas-for-create-update-read/example_d03_l01_02.py
stored = {"id": 1, "name": "Alpha"}
stored["description"] = "First"
changes = {"description": "Updated"}
print({**stored, **changes})

# d.update(other) copies other's keys and values into d.
stored.update(changes)
print(stored)
```

Output:

```text
{'id': 1, 'name': 'Alpha', 'description': 'Updated'}
{'id': 1, 'name': 'Alpha', 'description': 'Updated'}
```

The same both times: id and name kept, description updated. Stars build a new dictionary; update changes the existing one. We use both in the router.

## Workbase: what this lecture adds

### `alpha.json`: a project with a description

```json
{"name": "Alpha", "description": "First"}
```

### `update.json`: a partial update

```json
{"description": "Updated"}
```

### `app/schemas/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/project.py
from pydantic import BaseModel

class ProjectCreate(BaseModel):
    """What a client sends to create a project."""
    name: str
    description: str | None = None

class ProjectUpdate(BaseModel):
    """What a client may change in a project."""
    name: str | None = None
    description: str | None = None

class ProjectRead(BaseModel):
    """What a client sees of a project."""
    id: int
    name: str
    description: str | None = None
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
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
)

router = APIRouter(
    prefix="/projects", tags=["projects"]
)
_projects: dict[int, dict] = {}
_ids = count(1)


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
curl -s -o /dev/null --json @practice/day-03/01-schemas-for-create-update-read/alpha.json http://127.0.0.1:8000/projects
```

Expected:

```text

```

```bash
curl -s -X PATCH --json @practice/day-03/01-schemas-for-create-update-read/update.json http://127.0.0.1:8000/projects/1
```

Expected:

```text
{"id":1,"name":"Alpha","description":"Updated"}
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without exclude_unset, unsent fields overwrite the stored ones with None | `None` | `sent = changes.model_dump()` | `# path: fastapi-in-14-days/practice/day-03/01-schemas-for-create-update-read/unset_bug.py`<br>`sent = changes.model_dump(exclude_unset=True)` |
| Every field of an update model needs a default | `422` | `name: str` | `# path: fastapi-in-14-days/practice/day-03/01-schemas-for-create-update-read/optional_bug.py`<br>`name: str \| None = None` |

## Exercise

**Patch a profile** (`exercise_1_patch.py`)

- Given: a stored profile {'name': 'Ada', 'city': 'London'}
- Task: make a model with two optional fields, apply a change of city only, and print the profile
- Expected: `{'name': 'Ada', 'city': 'Paris'}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-03/01-schemas-for-create-update-read/exercise_1_patch.py
from pydantic import BaseModel

class ProfileUpdate(BaseModel):
    """What a client may change in a profile."""
    name: str | None = None
    city: str | None = None

profile = {"name": "Ada", "city": "London"}
change = ProfileUpdate(city="Paris")
sent = change.model_dump(exclude_unset=True)
profile.update(sent)
print(profile)
```

</details>

## Recap

1. **Why use a separate ProjectUpdate instead of reusing ProjectCreate?**
   Because an update may send any one field, so every field must be optional. Create needs a name.
2. **What would PATCH do to unsent fields without exclude unset?**
   Overwrite them with None, their default.

## Try it

Send a PATCH whose body is an empty pair of braces, and see that nothing changes.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
