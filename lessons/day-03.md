# Day 3: Pydantic validation, response models and your first tests

**Today's working output:** an API that rejects bad input, never leaks internal fields, and has a passing test suite.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Keep the server running in one terminal (`uvicorn app.main:app --reload`) and run each Validate command in a second terminal. Remember that saving a file restarts the server and empties the in-memory data, so each Validate creates what it needs.

---

## Lecture 1: Separate schemas for create, update and read (about 12 min)

One model should not do every job. We use three:

- `ProjectCreate`: what a client sends to create or replace a project
- `ProjectUpdate`: what a client may send to change some fields (every field optional)
- `ProjectRead`: what the API sends back (used from Lecture 3)

Create `app/schemas/project.py`:

<!-- file: app/schemas/project.py -->
```python
from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None = None
```

Replace `app/routers/projects.py`. It now imports its schemas, and the update schema powers a new `PATCH` route (if you did the Day 2 challenge, compare yours with this one):

<!-- file: app/routers/projects.py -->
```python
from itertools import count

from fastapi import APIRouter, HTTPException, status

from app.schemas.project import ProjectCreate, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects(limit: int = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}")
def replace_project(project_id: int, data: ProjectCreate) -> dict:
    project = {**_find(project_id), **data.model_dump()}
    _projects[project_id] = project
    return project


@router.patch("/{project_id}")
def update_project(project_id: int, data: ProjectUpdate) -> dict:
    project = _find(project_id)
    project.update(data.model_dump(exclude_unset=True))
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
```

`exclude_unset=True` keeps only the fields the client actually sent. That is what makes PATCH a partial update.

**Validate**
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha", "description": "First"}'
curl -s -X PATCH http://127.0.0.1:8000/projects/1 -H "Content-Type: application/json" -d '{"description": "Updated"}'
```
Expected: `{"id":1,"name":"Alpha","description":"Updated"}`. The name did not change.

**Recap**
1. Why use a separate `ProjectUpdate` instead of reusing `ProjectCreate`?
2. What would PATCH do to unsent fields without `exclude_unset=True`?

**Try it:** send a PATCH with `{}` as the body and see that nothing changes.

---

## Lecture 2: Field constraints, enums and query limits (about 15 min)

Validation rules belong in the schema. We add length limits, an enum for the project status, and bounds on `limit`.

Replace `app/schemas/project.py`:

<!-- file: app/schemas/project.py -->
```python
from enum import StrEnum

from pydantic import BaseModel, Field


class ProjectStatus(StrEnum):
    active = "active"
    archived = "archived"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = ProjectStatus.active


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus | None = None


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    status: ProjectStatus
```

Replace `app/routers/projects.py` (the only change is the `limit` parameter, now bounded between 1 and 100):

<!-- file: app/routers/projects.py -->
```python
from itertools import count
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.project import ProjectCreate, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects(limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}")
def replace_project(project_id: int, data: ProjectCreate) -> dict:
    project = {**_find(project_id), **data.model_dump()}
    _projects[project_id] = project
    return project


@router.patch("/{project_id}")
def update_project(project_id: int, data: ProjectUpdate) -> dict:
    project = _find(project_id)
    project.update(data.model_dump(exclude_unset=True))
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
```

**Validate**
```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "ab"}'
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "ab"}' | grep -o "String should have at least 3 characters"
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha", "status": "done"}' | grep -o "Input should be 'active' or 'archived'"
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8000/projects?limit=0"
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8000/projects?limit=101"
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
```
Expected: `422`, then `String should have at least 3 characters`, then `Input should be 'active' or 'archived'`, then `422`, then `422`, and finally `{"id":1,"name":"Alpha","description":null,"status":"active"}` followed by `201`.

**Recap**
1. Where did the error messages come from? Did you write them?
2. What does the `status` field do when the client leaves it out?

**Try it:** in `/docs`, open `POST /projects`, click Schema, and find your constraints. Pydantic put them in the docs for free.

---

## Lecture 3: Response models and hiding internal data (about 15 min)

Anything you return is sent to the client. Real records often hold fields clients must never see. We simulate one: each stored project gets an `internal_note`. A `response_model` filters every response down to the fields in `ProjectRead`.

Replace `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from itertools import count
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, "internal_note": "created via api", **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(project_id: int, data: ProjectCreate) -> dict:
    project = {**_find(project_id), **data.model_dump()}
    _projects[project_id] = project
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate) -> dict:
    project = _find(project_id)
    project.update(data.model_dump(exclude_unset=True))
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
```

**Validate**
```bash
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s http://127.0.0.1:8000/projects
```
Expected: `{"id":1,"name":"Alpha","description":null,"status":"active"}` and then `[{"id":1,"name":"Alpha","description":null,"status":"active"}]`. There is no `internal_note` anywhere, even though it is stored.

**Recap**
1. What does `response_model` do to the dictionary your function returns?
2. Why is it safer to declare what you return than to rely on remembering what to hide?

**Try it:** remove `response_model=ProjectRead` from the POST route, save, create a project and watch `internal_note` leak. Then put it back.

---

## Lecture 4: Your first tests with pytest (about 15 min)

A test is code that calls your app and checks the answer, so you do not have to check by hand.

Update `requirements.txt` and install:

<!-- file: requirements.txt -->
```
fastapi==0.166.0
uvicorn[standard]==0.56.0
pydantic-settings==2.16.4
pytest==9.2.0
httpx==0.29.0
```

```bash
pip install -r requirements.txt
```

Create `pytest.ini` so tests can import your `app` package:

<!-- file: pytest.ini -->
```
[pytest]
pythonpath = .
testpaths = tests
```

Create `tests/conftest.py`. The fixture below gives every test a clean, empty store. Tests must never depend on each other:

<!-- file: tests/conftest.py -->
```python
from itertools import count

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import projects


@pytest.fixture(autouse=True)
def reset_store():
    projects._projects.clear()
    projects._ids = count(1)


@pytest.fixture
def client():
    return TestClient(app)
```

Create `tests/test_health.py`:

<!-- file: tests/test_health.py -->
```python
def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

Create `tests/test_projects.py`:

<!-- file: tests/test_projects.py -->
```python
def test_create_project(client):
    response = client.post("/projects", json={"name": "Alpha"})
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }


def test_response_hides_internal_fields(client):
    response = client.post("/projects", json={"name": "Alpha"})
    assert "internal_note" not in response.json()


def test_short_name_is_rejected(client):
    response = client.post("/projects", json={"name": "ab"})
    assert response.status_code == 422


def test_missing_project_returns_404(client):
    response = client.get("/projects/999")
    assert response.status_code == 404
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `5 passed`. You may also see one deprecation warning about `httpx`. It is harmless; ignore it.

**Recap**
1. Why does `reset_store` run before every test?
2. What does `TestClient` let you do that `curl` does not?

**Try it:** change `"Alpha"` to `"Beta"` in `test_create_project`, run the tests, read the failure, and fix it.

---

## Daily exercise

Make `ProjectCreate` trim whitespace so that `"  Alpha  "` is stored as `"Alpha"`. Hint: `ConfigDict(str_strip_whitespace=True)`.

## Daily challenge

Write tests that prove all three of these return 422:
- `GET /projects?limit=0`
- `GET /projects?limit=101`
- a project description longer than 500 characters

## Done when

- Invalid input returns 422
- Responses contain only the fields of `ProjectRead`
- `python -m pytest` shows at least 3 passing tests
- Your work is committed. Run `scripts/student-finish-day.sh 3`.
