# Day 6: The Tasks API, routers and dependency injection

**Today's working output:** a complete Tasks API (create, list, read, update, delete) on SQLite, with thin route functions and a growing test suite.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

---

## Lecture 1: Dependencies that fetch a record or return 404 (about 12 min)

Almost every route in the project starts with the same three lines: look up a record, return 404 if it is missing, carry on. FastAPI dependencies let you write that once. A dependency is just a function; FastAPI calls it for you and passes its result into your route.

The rule for today: **a route function should be thin.** Parsing, validation and lookups happen before it runs. The function itself only does the one thing the endpoint is for.

Create `app/dependencies.py`:

<!-- file: app/dependencies.py -->
```python
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.project import Project

DbSession = Annotated[Session, Depends(get_db)]


def get_project_or_404(project_id: int, db: DbSession) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]
```

Notice that `get_project_or_404` takes `project_id` from the URL path, and `db` from another dependency. Dependencies can depend on dependencies.

Replace `app/routers/projects.py`. The `_find` helper is gone, and routes that need a project now just declare `project: ProjectDep`:

<!-- file: app/routers/projects.py -->
```python
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.dependencies import DbSession, ProjectDep
from app.models.project import Project
from app.models.task import Task
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.task import TaskCreate, TaskRead

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return db.scalars(select(Project).order_by(Project.id).limit(limit)).all()


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate, db: DbSession):
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: DbSession):
    project = db.scalars(
        select(Project).options(selectinload(Project.tasks)).where(Project.id == project_id)
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(data: ProjectCreate, project: ProjectDep, db: DbSession):
    for field, value in data.model_dump().items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(data: ProjectUpdate, project: ProjectDep, db: DbSession):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project: ProjectDep, db: DbSession) -> None:
    db.delete(project)
    db.commit()


@router.post("/{project_id}/tasks", status_code=status.HTTP_201_CREATED, response_model=TaskRead)
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
```

**Validate** (a refactor must not change behavior, and your tests prove it)
```bash
python -m pytest -q
```
Expected: a final line starting with `9 passed`.

**Recap**
1. Where does `project_id` in `get_project_or_404` come from?
2. What happens to the route function when the dependency raises `HTTPException`?
3. Why is it better to write the 404 check once?

**Try it:** call `GET /projects/999` in `/docs` and `PUT /projects/999`. Both give the same 404 from one place.

---

## Lecture 2: A router for tasks (about 15 min)

Task routes get their own router file. Creating a task is one of them, so it moves here from the projects router, along with a new endpoint that lists a project's tasks. This router has no prefix, because tasks are reached by two path families: `/projects/{id}/tasks` and `/tasks/{id}`.

Create `app/routers/tasks.py`:

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, status
from sqlalchemy import select

from app.dependencies import DbSession, ProjectDep
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead

router = APIRouter(tags=["tasks"])


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def list_tasks(project: ProjectDep, db: DbSession):
    return db.scalars(select(Task).where(Task.project_id == project.id).order_by(Task.id)).all()
```

Replace `app/routers/projects.py` once more. The only change: `create_task` and its imports are gone, because they now live in the tasks router:

<!-- file: app/routers/projects.py -->
```python
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.dependencies import DbSession, ProjectDep
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return db.scalars(select(Project).order_by(Project.id).limit(limit)).all()


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate, db: DbSession):
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: DbSession):
    project = db.scalars(
        select(Project).options(selectinload(Project.tasks)).where(Project.id == project_id)
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(data: ProjectCreate, project: ProjectDep, db: DbSession):
    for field, value in data.model_dump().items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(data: ProjectUpdate, project: ProjectDep, db: DbSession):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project: ProjectDep, db: DbSession) -> None:
    db.delete(project)
    db.commit()
```

Replace `app/main.py` to include the new router. Keep anything you added on Day 1:

<!-- file: app/main.py -->
```python
from fastapi import FastAPI

from app.core.config import settings
from app.routers import projects, tasks

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate** (empty database)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "One"}'
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "Two"}'
curl -s http://127.0.0.1:8000/projects/1/tasks
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/projects/999/tasks
```
Expected: a list of two tasks, `One` first, each like `{"id":1,"project_id":1,"title":"One","description":null,"status":"todo","priority":"medium","assignee_id":null,"due_date":null}`, and then `404`.

**Recap**
1. Why does the tasks router have no `prefix`?
2. Why does `list_projects`' route function stay short even though a lot happens in a request?

**Try it:** open `/docs` and see the new `tasks` section next to `projects`.

---

## Lecture 3: Read, update and delete a task (about 15 min)

Tasks are also reached by their own id: `/tasks/{task_id}`. First, the schema for updates. Look closely at how it differs from the project's update schema:

Replace `app/schemas/task.py`:

<!-- file: app/schemas/task.py -->
```python
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class TaskStatus(StrEnum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskPriority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    due_date: date | None = None


class TaskUpdate(BaseModel):
    # Required columns are typed `str`, not `str | None`, so an explicit null is rejected.
    # If the client leaves a field out, it is not validated and not touched (exclude_unset).
    title: str = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = None
    priority: TaskPriority = None
    due_date: date | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: int | None = None
    due_date: date | None = None
```

Replace `app/routers/tasks.py`. The new routes use a small helper for the lookup (you will turn it into a dependency in today's exercise):

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import DbSession, ProjectDep
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(tags=["tasks"])


def _find_task(db: Session, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def list_tasks(project: ProjectDep, db: DbSession):
    return db.scalars(select(Task).where(Task.project_id == project.id).order_by(Task.id)).all()


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: DbSession):
    return _find_task(db, task_id)


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(task_id: int, data: TaskUpdate, db: DbSession):
    task = _find_task(db, task_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: DbSession) -> None:
    db.delete(_find_task(db, task_id))
    db.commit()
```

**Validate** (empty database)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "One"}'
curl -s -X PATCH http://127.0.0.1:8000/tasks/1 -H "Content-Type: application/json" -d '{"status": "in_progress"}'
curl -s -o /dev/null -w "%{http_code}\n" -X PATCH http://127.0.0.1:8000/tasks/1 -H "Content-Type: application/json" -d '{"status": "finished"}'
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/tasks/999
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE http://127.0.0.1:8000/tasks/1
```
Expected: `{"id":1,"project_id":1,"title":"One","description":null,"status":"in_progress","priority":"medium","assignee_id":null,"due_date":null}`, then `422`, then `404`, then `204`.

**Recap**
1. Why is `title` typed `str` in `TaskUpdate` but `description` typed `str | None`?
2. What does `exclude_unset=True` do when a client sends only `{"status": "done"}`?
3. Who rejected the status `finished`, and where is the list of allowed values defined?

**Try it:** `PATCH /tasks/1` with `{"title": null}` in `/docs`. Read the error.

---

## Lecture 4: Validating relationships, and a bug from Day 3 (about 12 min)

**Assignees.** A task may be assigned to a user, and that user must exist. Today users cannot be created through the API yet (that is Day 7), so we will test this with a user inserted directly. On Day 9 this rule becomes stricter: the assignee must belong to the project's workspace.

**A bug we left behind.** Run this first (empty database, a project exists):

```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -o /dev/null -w "%{http_code}\n" -X PATCH http://127.0.0.1:8000/projects/1 -H "Content-Type: application/json" -d '{"name": null}'
```

It prints `500`, an Internal Server Error. The Day 3 `ProjectUpdate` accepts `null` for `name`, and the database refuses it. A server error means the client was told nothing useful. It should be a `422`. The fix is the same trick you saw in `TaskUpdate`.

Replace `app/schemas/project.py`:

<!-- file: app/schemas/project.py -->
```python
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.task import TaskRead


class ProjectStatus(StrEnum):
    active = "active"
    archived = "archived"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = ProjectStatus.active


class ProjectUpdate(BaseModel):
    # Required columns are typed `str`, so an explicit null is rejected (see TaskUpdate).
    name: str = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None
    status: ProjectStatus


class ProjectDetail(ProjectRead):
    tasks: list[TaskRead] = []
```

Add `assignee_id` to the task schemas. Replace `app/schemas/task.py`:

<!-- file: app/schemas/task.py -->
```python
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class TaskStatus(StrEnum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskPriority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    assignee_id: int | None = None
    due_date: date | None = None


class TaskUpdate(BaseModel):
    # Required columns are typed `str`, not `str | None`, so an explicit null is rejected.
    # If the client leaves a field out, it is not validated and not touched (exclude_unset).
    title: str = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = None
    priority: TaskPriority = None
    assignee_id: int | None = None
    due_date: date | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: int | None = None
    due_date: date | None = None
```

Replace `app/routers/tasks.py`. A new helper checks the assignee before saving:

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import DbSession, ProjectDep
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(tags=["tasks"])


def _find_task(db: Session, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


def _check_assignee(db: Session, assignee_id: int | None) -> None:
    if assignee_id is not None and db.get(User, assignee_id) is None:
        raise HTTPException(status_code=422, detail="Assignee not found")


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    _check_assignee(db, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def list_tasks(project: ProjectDep, db: DbSession):
    return db.scalars(select(Task).where(Task.project_id == project.id).order_by(Task.id)).all()


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: DbSession):
    return _find_task(db, task_id)


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(task_id: int, data: TaskUpdate, db: DbSession):
    task = _find_task(db, task_id)
    _check_assignee(db, data.assignee_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: DbSession) -> None:
    db.delete(_find_task(db, task_id))
    db.commit()
```

**Validate** (empty database)
```bash
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -o /dev/null -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "One"}'
curl -s -X PATCH http://127.0.0.1:8000/tasks/1 -H "Content-Type: application/json" -d '{"assignee_id": 999}'
curl -s -o /dev/null -w "%{http_code}\n" -X PATCH http://127.0.0.1:8000/projects/1 -H "Content-Type: application/json" -d '{"name": null}'
```
Expected: `{"detail":"Assignee not found"}` and then `422` (the bug is fixed).

**Recap**
1. Why is a 500 the wrong answer for `{"name": null}`, and a 422 the right one?
2. Why do we check the assignee before saving the task?
3. What is the difference between "the field is missing" and "the field is null" in a PATCH body?

**Try it:** `PATCH /tasks/1` with `{"due_date": null}`. It is allowed, because a task may have no due date. Compare it with `{"title": null}`.

---

## Lecture 5: Tests for the Tasks API (about 15 min)

Replace `tests/test_projects.py`. One test is new: the null name on PATCH:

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


def test_null_name_is_rejected_on_patch(client):
    project_id = client.post("/projects", json={"name": "Alpha"}).json()["id"]
    response = client.patch(f"/projects/{project_id}", json={"name": None})
    assert response.status_code == 422
```

Replace `tests/test_tasks.py`. The first four tests are from Day 5. The rest are new:

<!-- file: tests/test_tasks.py -->
```python
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.task import Task
from app.models.user import User


def _make_project(client, name="Alpha"):
    return client.post("/projects", json={"name": name}).json()["id"]


def _make_task(client, title="Write spec"):
    project_id = _make_project(client)
    return client.post(f"/projects/{project_id}/tasks", json={"title": title}).json()["id"]


def test_created_task_appears_nested_in_project(client):
    project_id = _make_project(client)
    response = client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert response.status_code == 201
    project = client.get(f"/projects/{project_id}").json()
    assert [task["title"] for task in project["tasks"]] == ["Write spec"]


def test_task_for_missing_project_returns_404(client):
    response = client.post("/projects/999/tasks", json={"title": "Orphan"})
    assert response.status_code == 404


def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_a_project_deletes_its_tasks(client, db):
    project_id = _make_project(client)
    client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert db.scalars(select(Task)).all() == []


def test_list_tasks_for_a_project(client):
    project_id = _make_project(client)
    client.post(f"/projects/{project_id}/tasks", json={"title": "One"})
    client.post(f"/projects/{project_id}/tasks", json={"title": "Two"})
    response = client.get(f"/projects/{project_id}/tasks")
    assert [task["title"] for task in response.json()] == ["One", "Two"]


def test_update_changes_only_the_sent_fields(client):
    task_id = _make_task(client)
    response = client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["title"] == "Write spec"


def test_invalid_status_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(f"/tasks/{task_id}", json={"status": "finished"})
    assert response.status_code == 422


def test_null_title_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(f"/tasks/{task_id}", json={"title": None})
    assert response.status_code == 422


def test_missing_assignee_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(f"/tasks/{task_id}", json={"assignee_id": 999})
    assert response.status_code == 422
    assert response.json()["detail"] == "Assignee not found"


def test_existing_user_can_be_assigned(client, db):
    user = User(email="ana@example.com", full_name="Ana", hashed_password="x")
    db.add(user)
    db.commit()
    task_id = _make_task(client)
    response = client.patch(f"/tasks/{task_id}", json={"assignee_id": user.id})
    assert response.status_code == 200
    assert response.json()["assignee_id"] == user.id


def test_missing_task_returns_404(client):
    assert client.get("/tasks/999").status_code == 404


def test_delete_task(client):
    task_id = _make_task(client)
    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.get(f"/tasks/{task_id}").status_code == 404
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `18 passed`.

**Recap**
1. Which tests would have caught the Day 3 null bug, and why did we not have them?
2. Why does `test_existing_user_can_be_assigned` use both `client` and `db`?

**Try it:** break `_check_assignee` on purpose (make it always return), run the tests, and see which ones fail. Then undo.

---

## Daily exercise

`_find_task` is the same pattern as `get_project_or_404`. Turn it into a dependency `get_task_or_404` in `app/dependencies.py`, add `TaskDep = Annotated[Task, Depends(get_task_or_404)]`, and use `TaskDep` in `get_task`, `update_task` and `delete_task`. Your tests must still pass.

## Daily challenge

Prevent a task from being created with a due date in the past. Use a Pydantic `field_validator` on `TaskCreate.due_date`, then write a test that proves it returns 422.

## Done when

- Task create, list, read, update and delete all work against SQLite
- Tests cover create and update, and `python -m pytest` passes
- No route function is longer than about 15 lines
- Your work is committed. Run `scripts/student-finish-day.sh 6`.
