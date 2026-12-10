# Day 10: Comments, and one consistent error format

**Today's working output:** members can discuss tasks through comments, and every error the API ever returns has the same shape.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Run the server in one terminal and the Validate commands in a second terminal. Each Validate that uses the server assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

Several Validates use the helper from Day 9: `source scripts/dev-users.sh` gives you `$ANA`, `$BOB`, `$CAROL` and the `call` function.

---

## Lecture 1: The comments table (about 12 min)

A comment belongs to a task, and was written by a user. That is two foreign keys. Deleting a task deletes its comments, like tasks follow their project.

Create `app/models/comment.py`:

<!-- file: app/models/comment.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    task: Mapped["Task"] = relationship(back_populates="comments")
    author: Mapped["User"] = relationship()
```

Replace `app/models/task.py` to add the other side of the relationship:

<!-- file: app/models/task.py -->
```python
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(2000), default=None)
    status: Mapped[str] = mapped_column(String(20), default="todo")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="tasks")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )
```

Replace `app/models/__init__.py`:

<!-- file: app/models/__init__.py -->
```python
from app.models.comment import Comment  # noqa: F401
from app.models.membership import Membership  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.task import Task  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.workspace import Workspace  # noqa: F401
```

Generate and apply the migration:

```bash
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m "create comments table"
alembic upgrade head
```

**Validate**
```bash
python -c "from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))"
```
Expected: `['alembic_version', 'comments', 'memberships', 'projects', 'tasks', 'users', 'workspaces']`.

**Recap**
1. Which two foreign keys does a comment have, and what does each one point to?
2. What does `cascade="all, delete-orphan"` on `Task.comments` do?

**Try it:** open the new migration file and find the two `ForeignKeyConstraint` entries.

---

## Lecture 2: Comment endpoints, and never trusting the request body (about 15 min)

Two endpoints: add a comment to a task, and list a task's comments. Anyone who can see the task (a member of its workspace) can comment (rule 3). `TaskDep` already makes outsiders get a 404.

**The author is never taken from the request.** The client could send `"author_id": 1` and pretend to be someone else. The schema does not even have that field, and the route takes the author from the logged-in user.

Create `app/schemas/comment.py`:

<!-- file: app/schemas/comment.py -->
```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime
```

Create `app/routers/comments.py`:

<!-- file: app/routers/comments.py -->
```python
from fastapi import APIRouter, status
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession, TaskDep
from app.models.comment import Comment
from app.schemas.comment import CommentCreate, CommentRead

router = APIRouter(tags=["comments"])


@router.post(
    "/tasks/{task_id}/comments",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentRead,
)
def create_comment(data: CommentCreate, task: TaskDep, user: CurrentUser, db: DbSession):
    comment = Comment(task_id=task.id, author_id=user.id, body=data.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/tasks/{task_id}/comments", response_model=list[CommentRead])
def list_comments(task: TaskDep, db: DbSession):
    return db.scalars(select(Comment).where(Comment.task_id == task.id).order_by(Comment.id)).all()
```

Replace `app/main.py` to include the router:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.dependencies import get_current_user
from app.routers import auth, comments, projects, tasks, users, workspaces

app = FastAPI(title=settings.app_name, version=settings.app_version)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Validate** (empty database)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}' > /dev/null
call $ANA POST /workspaces/1/projects '{"name": "Alpha"}' > /dev/null
call $ANA POST /projects/1/tasks '{"title": "One"}' > /dev/null
call $BOB POST /tasks/1/comments '{"body": "Looks good", "author_id": 1}'
call $ANA GET /tasks/1/comments
call $CAROL GET /tasks/1/comments
call $BOB POST /tasks/1/comments '{"body": ""}'
```
Expected, in order:
- `{"id":1,"task_id":1,"author_id":2,"body":"Looks good","created_at":"..."}` then `201`. The timestamp is the current time. **`author_id` is 2 (Bob), even though the request said 1.**
- the same comment inside a list, then `200`
- Carol is an outsider: `{"detail":"Task not found"}` then `404`
- an empty body is refused: a `422` (we make this error friendlier in Lecture 3)

**Recap**
1. Why does the schema not have an `author_id` field?
2. Why does Carol get a 404 and not a 403?
3. What would happen if `CommentCreate` did have `author_id`?

**Try it:** list the comments as Bob, and check that `created_at` is filled in even though you never sent it. Who filled it in?

---

## Lecture 3: One error format everywhere (about 15 min)

Look at the errors this API returns today. There are three shapes:

- `{"detail": "Workspace not found"}` for errors we raise
- `{"detail": [{"type": "...", "loc": [...], ...}]}` for validation errors
- plain text `Internal Server Error` for crashes

A client has to handle all three. We define **one** shape for everything:

```json
{"error": {"code": "not_found", "message": "Workspace not found"}}
```

`code` is a stable word a program can check. `message` is for humans. Validation errors also get a `details` list that names each bad field.

We do it with **exception handlers**: functions FastAPI calls when an exception reaches the top, so no route has to change. Create `app/core/errors.py`:

<!-- file: app/core/errors.py -->
```python
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "unprocessable",
}


def error_body(code: str, message: str, details: list | None = None) -> dict:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return body


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = ERROR_CODES.get(exc.status_code, f"http_{exc.status_code}")
        return JSONResponse(
            error_body(code, str(exc.detail)),
            status_code=exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            error_body("validation_error", "Request validation failed", details),
            status_code=422,
        )
```

Notice `headers=exc.headers`. Without it the `WWW-Authenticate` header we added on Day 8 would be lost.

Replace `app/main.py` to register the handlers:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.dependencies import get_current_user
from app.routers import auth, comments, projects, tasks, users, workspaces

app = FastAPI(title=settings.app_name, version=settings.app_version)
register_error_handlers(app)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Your existing tests read the old shape (`["detail"]`). Update them with one command:

```bash
sed -i 's/\["detail"\]/["error"]["message"]/' tests/test_login.py tests/test_tasks.py tests/test_workspaces.py
```

Create `tests/test_errors.py`:

<!-- file: tests/test_errors.py -->
```python
def test_not_found_uses_the_error_format(auth_client):
    response = auth_client.get("/projects/999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Project not found"}}


def test_missing_token_uses_the_error_format(client):
    response = client.get("/users/me")
    assert response.status_code == 401
    assert response.json() == {"error": {"code": "unauthorized", "message": "Not authenticated"}}
    assert response.headers["www-authenticate"] == "Bearer"


def test_duplicate_email_uses_the_error_format(client):
    registration = {"email": "ana@example.com", "full_name": "Ana", "password": "s3cret-pass"}
    client.post("/auth/register", json=registration)
    response = client.post("/auth/register", json=registration)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_validation_errors_name_the_bad_field(auth_client, workspace_id):
    response = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "ab"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "body.name"


def test_unknown_route_uses_the_error_format(client):
    response = client.get("/nowhere")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}
```

**Validate** (empty database, server running)
```bash
source scripts/dev-users.sh
call $ANA GET /workspaces/99
call $ANA POST /workspaces '{"name": ""}'
curl -s -w "\n%{http_code}\n" http://127.0.0.1:8000/workspaces
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/login -d "username=ana@example.com&password=wrong"
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "ana@example.com", "full_name": "Ana", "password": "s3cret-pass"}'
call $ANA GET /nowhere
python -m pytest -q
```
Expected, in order:
- `{"error":{"code":"not_found","message":"Workspace not found"}}` then `404`
- `{"error":{"code":"validation_error","message":"Request validation failed","details":[{"field":"body.name","message":"String should have at least 1 character"}]}}` then `422`
- `{"error":{"code":"unauthorized","message":"Not authenticated"}}` then `401`
- `{"error":{"code":"unauthorized","message":"Incorrect email or password"}}` then `401`
- `{"error":{"code":"conflict","message":"Email already registered"}}` then `409`
- `{"error":{"code":"not_found","message":"Not Found"}}` then `404`
- a final test line starting with `49 passed`

**Recap**
1. Why is `code` separate from `message`? Who reads each one?
2. Why did we not have to change any route?
3. What breaks if `headers=exc.headers` is missing?

**Try it:** in `/docs`, send an invalid project and read the `details` list. Compare it with the old shape.

---

## Lecture 4: Errors nobody planned for (about 12 min)

Two more kinds of error can escape your code:

1. **A database integrity error** you did not catch locally. Today `register` and `add_member` catch theirs, but a future route might forget. The safe default is a clean 409, and **never the raw database message**, which can reveal table and column names.
2. **Any other crash.** The client must get the same error shape, and **no internal details**. The real error goes to the server log, where you can read it.

Replace `app/core/errors.py` with the complete version:

<!-- file: app/core/errors.py -->
```python
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("workbase")

ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "unprocessable",
}


def error_body(code: str, message: str, details: list | None = None) -> dict:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return body


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = ERROR_CODES.get(exc.status_code, f"http_{exc.status_code}")
        return JSONResponse(
            error_body(code, str(exc.detail)),
            status_code=exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            error_body("validation_error", "Request validation failed", details),
            status_code=422,
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error(request: Request, exc: IntegrityError):
        logger.warning("Unhandled integrity error: %s", exc)
        return JSONResponse(
            error_body("conflict", "The request conflicts with existing data"),
            status_code=409,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            error_body("internal_error", "Internal server error"),
            status_code=500,
        )
```

These two situations are hard to trigger on purpose, so the tests add a temporary route that raises them, call it, and remove it. Add two tests to the end of `tests/test_errors.py`:

<!-- append: tests/test_errors.py -->
```python
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.main import app


def _call_temporary_route(handler):
    app.add_api_route("/__temporary", handler)
    try:
        return TestClient(app, raise_server_exceptions=False).get("/__temporary")
    finally:
        app.router.routes.pop()


def test_uncaught_integrity_error_is_a_409_without_sql():
    def handler():
        raise IntegrityError("INSERT INTO secret_table", {}, Exception("UNIQUE failed: secret.x"))

    response = _call_temporary_route(handler)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert "secret" not in response.text


def test_unexpected_crash_is_a_500_without_details():
    def handler():
        raise RuntimeError("secret internal detail")

    response = _call_temporary_route(handler)
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "Internal server error"}
    }
```

### A review of the status codes in Workbase

| Code | Meaning here | Example |
| --- | --- | --- |
| 200 | OK | reading or updating something |
| 201 | Created | a new project, task, comment or user |
| 204 | Done, no body | deleting |
| 401 | Not logged in, or bad token | missing or expired token, wrong password |
| 403 | Logged in, known to exist, not allowed | a member deleting a project |
| 404 | Not found, **or not yours** | a project in someone else's workspace |
| 409 | Conflicts with existing data | duplicate email, last owner |
| 422 | The request itself is invalid | bad field, unknown assignee |
| 500 | Our fault | a bug, always logged |

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `51 passed`.

**Recap**
1. Why must a 500 response never include the exception message?
2. Where does the real error go?
3. Which status code do you return when the user is logged in but not allowed, and which when they must not even learn that the thing exists?

**Try it:** change the 500 test's message to something else, run the tests, and watch it fail. Then undo.

---

## Lecture 5: Tests for comments (about 12 min)

Create `tests/test_comments.py`:

<!-- file: tests/test_comments.py -->
```python
from sqlalchemy import select

from app.models.comment import Comment


def _make_task(client, workspace_id):
    project_id = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"}).json()["id"]
    return client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]


def test_author_comes_from_the_token_not_the_body(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    task_id = _make_task(auth_client, workspace_id)
    response = bob.post(f"/tasks/{task_id}/comments", json={"body": "Looks good", "author_id": 1})
    assert response.status_code == 201
    assert response.json()["author_id"] == bob_id
    assert response.json()["body"] == "Looks good"


def test_comments_are_listed_oldest_first(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "First"})
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "Second"})
    response = auth_client.get(f"/tasks/{task_id}/comments")
    assert [comment["body"] for comment in response.json()] == ["First", "Second"]


def test_outsider_cannot_read_or_write_comments(auth_client, make_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    carol = make_client("carol@example.com", "Carol")
    assert carol.get(f"/tasks/{task_id}/comments").status_code == 404
    assert carol.post(f"/tasks/{task_id}/comments", json={"body": "Hi"}).status_code == 404


def test_empty_comment_is_rejected(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.post(f"/tasks/{task_id}/comments", json={"body": ""})
    assert response.status_code == 422


def test_comment_on_a_missing_task_is_404(auth_client):
    assert auth_client.post("/tasks/999/comments", json={"body": "Hi"}).status_code == 404


def test_deleting_a_task_deletes_its_comments(auth_client, db, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "Bye"})
    assert auth_client.delete(f"/tasks/{task_id}").status_code == 204
    assert db.scalars(select(Comment)).all() == []
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `57 passed`.

**Recap**
1. Which test proves a client cannot pretend to be someone else?
2. Which test proves the cascade from Day 5 reaches comments?

**Try it:** in `create_comment`, replace `author_id=user.id` with `author_id=1`, run the tests, and see which test notices. Then undo.

---

## Daily exercise

Let authors delete their own comments with `DELETE /comments/{comment_id}`. Rules: an outsider gets 404, a member who is not the author gets 403, the author gets 204. The comment lookup must be scoped to the user's workspaces, like `get_task_or_404`.

## Daily challenge

Write tests proving that a 404, a 401 and a 409 response all have exactly the same shape: a single `error` key holding exactly `code` and `message`.

## Done when

- Comments can be created and listed, with the author taken from the token
- Every error response, including 401, 403, 404, 409, 422 and 500, uses the `{"error": {...}}` shape
- `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 10`.
