# Day 2: Routes, HTTP methods and parameters

**Today's working output:** a complete Projects CRUD API, working end to end in Swagger, using in-memory data.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Before you start, run the server in one terminal and keep it running:

```bash
uvicorn app.main:app --reload
```

Run every Validate command in a second terminal.

> **Important:** data lives in memory. Every time you save a file, the reloading server restarts and the data is empty again. That is why each Validate below starts by creating what it needs. Real storage arrives on Day 4.

---

## Lecture 1: Routers and your first list endpoint (about 10 min)

Routes live in routers, not in `main.py`. A router groups related routes under one prefix.

Create `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from fastapi import APIRouter

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}


@router.get("")
def list_projects() -> list[dict]:
    return list(_projects.values())
```

Update `app/main.py` to include the router. Keep anything you added yourself on Day 1 (the exercise or the challenge):

<!-- file: app/main.py -->
```python
from fastapi import FastAPI

from app.core.config import settings
from app.routers import projects

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(projects.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate**
```bash
curl -s http://127.0.0.1:8000/projects
```
Expected: `[]`. Open `/docs`: there is now a `projects` section.

**Recap**
1. What does `prefix="/projects"` save you from repeating?
2. Why use a router instead of putting every route in `main.py`?

**Try it:** change the router's `tags` to `["Projects"]` and see how the heading in `/docs` changes.

---

## Lecture 2: Path parameters and 404 errors (about 12 min)

A path parameter is part of the URL. FastAPI converts it to the type you declare, and rejects values that do not fit.

Replace `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}


@router.get("")
def list_projects() -> list[dict]:
    return list(_projects.values())


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
```

**Validate**
```bash
curl -s -w "\n%{http_code}\n" http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/projects/abc
```
Expected: `{"detail":"Project not found"}` then `404`, and then `422`.

**Recap**
1. Why does `/projects/abc` return 422 and not 404?
2. What is the difference between returning an error and raising `HTTPException`?

**Try it:** change the detail message, save, and call the endpoint again.

---

## Lecture 3: Request bodies and creating projects (about 15 min)

A POST carries data in its body. A Pydantic model describes what the body must look like. Day 3 goes deeper into validation.

Replace `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from itertools import count

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


class ProjectIn(BaseModel):
    name: str
    description: str | None = None


@router.get("")
def list_projects() -> list[dict]:
    return list(_projects.values())


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectIn) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
```

**Validate**
```bash
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{}'
curl -s http://127.0.0.1:8000/projects
```
Expected: `{"id":1,"name":"Alpha","description":null}` then `201`, and then `422`, and then `[{"id":1,"name":"Alpha","description":null}]`.

**Recap**
1. Why does a successful POST return 201 and not 200?
2. What happens when the body is missing `name`, and who produced that error?

**Try it:** in `/docs`, use Try it out on `POST /projects` to create a project with a description.

---

## Lecture 4: Replacing and deleting, and removing repetition (about 15 min)

PUT replaces a whole record. DELETE removes it and returns 204, which means success with no body. All three routes that take an id now repeat the same 404 check, so we move it into one helper.

Replace `app/routers/projects.py`:

<!-- file: app/routers/projects.py -->
```python
from itertools import count

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


class ProjectIn(BaseModel):
    name: str
    description: str | None = None


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects() -> list[dict]:
    return list(_projects.values())


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectIn) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}")
def replace_project(project_id: int, data: ProjectIn) -> dict:
    _find(project_id)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
```

**Validate** (the server restarted, so create a project first)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -X PUT http://127.0.0.1:8000/projects/1 -H "Content-Type: application/json" -d '{"name": "Alpha v2", "description": "Renamed"}'
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE http://127.0.0.1:8000/projects/1
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/projects/1
```
Expected: `{"id":1,"name":"Alpha v2","description":"Renamed"}`, then `204`, then `404`.

**Recap**
1. What is the difference between PUT and PATCH?
2. Why does DELETE return 204 and no body?

**Try it:** call `PUT /projects/999` in `/docs` and read the error.

---

## Lecture 5: Query parameters (about 10 min)

A query parameter is the optional part of a URL after `?`. Any function parameter that is not in the path becomes one.

Replace the `list_projects` function in `app/routers/projects.py` so it reads like this. The rest of the file stays the same:

```python
@router.get("")
def list_projects(limit: int = 10) -> list[dict]:
    return list(_projects.values())[:limit]
```

Your full file now matches this:

<!-- file: app/routers/projects.py -->
```python
from itertools import count

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


class ProjectIn(BaseModel):
    name: str
    description: str | None = None


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects(limit: int = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectIn) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}")
def replace_project(project_id: int, data: ProjectIn) -> dict:
    _find(project_id)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
```

**Validate**
```bash
for n in A B C; do curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d "{\"name\": \"$n\"}"; done
curl -s "http://127.0.0.1:8000/projects?limit=2"
```
Expected: `[{"id":1,"name":"A","description":null},{"id":2,"name":"B","description":null}]`.

**Recap**
1. How does FastAPI know `limit` is a query parameter and `project_id` is a path parameter?
2. What happens if someone calls `/projects?limit=abc`?

**Try it:** call `/projects?limit=1` and `/projects` and compare the results.

---

## Daily exercise

Add a `name` query parameter to `GET /projects` that returns only projects whose name contains that text.

## Daily challenge

Add `PATCH /projects/{project_id}` that updates only the fields you send. Hint: look at `model_dump(exclude_unset=True)`.

## Done when

- Projects CRUD works end to end in Swagger
- The status codes are right: 201 on create, 200 on read and update, 204 on delete, 404 for a missing project
- Your work is committed. Run `scripts/student-finish-day.sh 2`.
