# Day 10, Lecture 3: One error format everywhere

*FastAPI in 14 Days · Day 10 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Give every error the same shape: `{"error": {"code": ..., "message": ..., "details": ...}}`.

## Key ideas

- `@app.exception_handler(StarletteHTTPException)` reshapes every HTTP error, ours and FastAPI's.
- Register for Starlette's `HTTPException`, the one routing raises for unknown paths.
- `RequestValidationError`: `exc.errors()` names each bad field; the handler lists them in `details`.
- A handler must pass the exception's headers on, such as `WWW-Authenticate`.
- `JSONResponse(status_code=..., content=...)` builds the answer.

## Commands

```bash
mkdir -p practice/day-10/03-one-error-format
python practice/day-10/03-one-error-format/example_d10_l03_01.py
python practice/day-10/03-one-error-format/example_d10_l03_02.py
python practice/day-10/03-one-error-format/class_bug.py
python practice/day-10/03-one-error-format/headers_bug.py
python practice/day-10/03-one-error-format/exercise_1_error_body.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA GET /workspaces/99
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-10/03-one-error-format/empty-name.json
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/workspaces
curl -s -w '\n%{http_code}\n' -d username=ana@example.com -d password=wrong http://127.0.0.1:8000/auth/login
curl -s -w '\n%{http_code}\n' --json @practice/day-10/03-one-error-format/ana.json http://127.0.0.1:8000/auth/register
source scripts/dev-users.sh && call $ANA GET /nowhere
python -m pytest -q
```

## Examples

### `example_d10_l03_01.py`: an exception handler reshapes every HTTPException, ours and FastAPI's

```python
# path: fastapi-in-14-days/practice/day-10/03-one-error-format/example_d10_l03_01.py
from fastapi import FastAPI, Request
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

app = FastAPI()

# exception_handler(E) runs this async function on E:
@app.exception_handler(StarletteHTTPException)
async def http_error(
    request: Request, exc: StarletteHTTPException
):
    """Answer an HTTP error in our format."""
    body = {"error": {"message": str(exc.detail)}}
    # JSONResponse(body, status_code=n) sends JSON.
    return JSONResponse(
        body, status_code=exc.status_code
    )

@app.get("/things/{thing_id}")
def thing(thing_id: int) -> dict:
    """Never find a thing."""
    raise HTTPException(404, "Thing not found")

client = TestClient(app)
print(client.get("/things/1").json())
print(client.get("/nowhere").json())
```

Output:

```text
{'error': {'message': 'Thing not found'}}
{'error': {'message': 'Not Found'}}
```

Thing not found, and not found, both in the new shape. The second never reached a route: FastAPI raised it for the unknown path, as Starlette's HTTPException. Registering for that class catches both.

### `example_d10_l03_02.py`: RequestValidationError: name each bad field

```python
# path: fastapi-in-14-days/practice/day-10/03-one-error-format/example_d10_l03_02.py
from fastapi import FastAPI, Request
from fastapi.exceptions import (
    RequestValidationError,
)
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
):
    """List each invalid field."""
    details = []

    # exc.errors(): one dict per problem, with loc and msg:
    for error in exc.errors():
        loc = error["loc"]
        # ".".join(parts) puts dots between the parts.
        field = ".".join(str(p) for p in loc)
        message = error["msg"]
        details.append(
            {"field": field, "message": message}
        )
    return JSONResponse(
        {"details": details}, status_code=422
    )

class ProjectCreate(BaseModel):
    """What a client sends for a project."""
    name: str = Field(min_length=3)

@app.post("/projects")
def create(data: ProjectCreate) -> dict:
    """Accept the project."""
    return {}

client = TestClient(app)
short = {"name": "ab"}
response = client.post("/projects", json=short)
print(response.json())
```

Output:

```text
{'details': [{'field': 'body.name', 'message': 'String should have at least 3 characters'}]}
```

One detail: the field body dot name, with string should have at least three characters. loc is the path to the bad value, starting with where it was: the body.

## Workbase: what this lecture adds

### `empty-name.json`: a workspace with an empty name

```json
{"name": ""}
```

### `ana.json`: Ana, again

```json
{"email": "ana@example.com", "full_name": "Ana", "password": "s3cret-pass"}
```

### `app/core/errors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/errors.py
from fastapi import FastAPI, Request
from fastapi.exceptions import (
    RequestValidationError,
)
from fastapi.responses import JSONResponse
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "unprocessable",
}

def error_body(
    code: str,
    message: str,
    details: list | None = None,
) -> dict:
    """The error format every answer uses."""
    body = {
        "error": {
            "code": code,
            "message": message,
        }
    }

    if details:
        body["error"]["details"] = details
    return body

def register_error_handlers(app: FastAPI) -> None:
    """Make every error use the one format."""

    @app.exception_handler(StarletteHTTPException)
    async def http_error(
        request: Request,
        exc: StarletteHTTPException,
    ):
        """An HTTP error, in the error format."""
        code = ERROR_CODES.get(
            exc.status_code,
            f"http_{exc.status_code}",
        )
        return JSONResponse(
            error_body(code, str(exc.detail)),
            status_code=exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request,
        exc: RequestValidationError,
    ):
        """A 422, listing each invalid field."""
        details = [
            {
                "field": ".".join(
                    str(part)

                    for part in error["loc"]
                ),
                "message": error["msg"],
            }

            for error in exc.errors()
        ]
        return JSONResponse(
            error_body(
                "validation_error",
                "Request validation failed",
                details,
            ),
            status_code=422,
        )
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.core.errors import (
    register_error_handlers,
)
from app.dependencies import get_current_user
from app.routers import (
    auth,
    comments,
    projects,
    tasks,
    users,
    workspaces,
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
register_error_handlers(app)
protected = [Depends(get_current_user)]
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(
    workspaces.router, dependencies=protected
)
app.include_router(
    projects.router, dependencies=protected
)
app.include_router(
    tasks.router, dependencies=protected
)
app.include_router(
    comments.router, dependencies=protected
)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

### `tests/test_login.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_login.py
REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}
LOGIN = {
    "username": "ana@example.com",
    "password": "s3cret-pass",
}

def _token(client):
    """Register Ana, log in, give the token."""
    client.post(
        "/auth/register", json=REGISTRATION
    )
    return client.post(
        "/auth/login", data=LOGIN
    ).json()["access_token"]

def test_login_returns_a_bearer_token(client):
    client.post(
        "/auth/register", json=REGISTRATION
    )
    response = client.post(
        "/auth/login", data=LOGIN
    )
    assert response.status_code == 200
    assert (
        response.json()["token_type"] == "bearer"
    )
    assert response.json()["access_token"]

def test_wrong_password_is_rejected(client):
    client.post(
        "/auth/register", json=REGISTRATION
    )
    response = client.post(
        "/auth/login",
        data={**LOGIN, "password": "wrong-pass"},
    )
    assert response.status_code == 401
    assert (
        response.json()["error"]["message"]
        == "Incorrect email or password"
    )

def test_unknown_email_gets_the_same_answer(
    client,
):
    response = client.post(
        "/auth/login",
        data={
            **LOGIN,
            "username": "nobody@example.com",
        },
    )
    assert response.status_code == 401
    assert (
        response.json()["error"]["message"]
        == "Incorrect email or password"
    )

def test_token_opens_the_me_endpoint(client):
    token = _token(client)
    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )
    assert response.status_code == 200
    assert (
        response.json()["email"]
        == "ana@example.com"
    )

def test_protected_routes_require_a_token(client):
    assert (
        client.get("/workspaces").status_code
        == 401
    )
    assert (
        client.post(
            "/workspaces", json={"name": "Acme"}
        ).status_code
        == 401
    )
    assert (
        client.get("/projects/1").status_code
        == 401
    )
    assert (
        client.get("/tasks/1").status_code == 401
    )
    assert (
        client.get("/users/me").status_code == 401
    )

def test_public_routes_stay_public(client):
    assert (
        client.get("/health").status_code == 200
    )
    assert (
        client.post(
            "/auth/register", json=REGISTRATION
        ).status_code
        == 201
    )

def test_patch_me_updates_only_the_name(
    auth_client,
):
    response = auth_client.patch(
        "/users/me",
        json={"full_name": "New Name"},
    )
    assert response.status_code == 200
    assert (
        response.json()["full_name"] == "New Name"
    )
    assert (
        response.json()["email"]
        == "tester@example.com"
    )
```

### `tests/test_tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tasks.py
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.task import Task

def _make_project(
    client, workspace_id, name="Alpha"
):
    """Create a project; give its id."""
    return client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": name},
    ).json()["id"]

def _make_task(
    client, workspace_id, title="Write spec"
):

    """Create a task; give its id."""
    project_id = _make_project(
        client, workspace_id
    )
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": title},
    ).json()["id"]

def test_created_task_appears_nested_in_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    response = auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert response.status_code == 201
    project = auth_client.get(
        f"/projects/{project_id}"
    ).json()
    assert [
        task["title"] for task in project["tasks"]
    ] == ["Write spec"]

def test_task_for_missing_project_returns_404(
    auth_client,
):
    response = auth_client.post(
        "/projects/999/tasks",
        json={"title": "Orphan"},
    )
    assert response.status_code == 404

def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))

    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_project_deletes_its_tasks(
    auth_client, db, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert (
        auth_client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Task)).all() == []

def test_list_tasks_for_a_project(
    auth_client, workspace_id
):
    project_id = _make_project(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    )
    auth_client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Two"},
    )
    response = auth_client.get(
        f"/projects/{project_id}/tasks"
    )
    assert [
        task["title"] for task in response.json()
    ] == ["One", "Two"]

def test_update_changes_only_the_sent_fields(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert response.status_code == 200
    assert (
        response.json()["status"] == "in_progress"
    )
    assert (
        response.json()["title"] == "Write spec"
    )

def test_invalid_status_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"status": "finished"},
    )
    assert response.status_code == 422

def test_null_title_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}", json={"title": None}
    )
    assert response.status_code == 422

def test_unknown_assignee_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": 999},
    )
    assert response.status_code == 422
    assert (
        response.json()["error"]["message"]
        == "Assignee must be a member of the"
        " workspace"
    )

def test_a_member_can_be_assigned(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": bob_id},
    )
    assert response.status_code == 200
    assert (
        response.json()["assignee_id"] == bob_id
    )

def test_missing_task_returns_404(auth_client):
    assert (
        auth_client.get("/tasks/999").status_code
        == 404
    )

def test_delete_task(auth_client, workspace_id):
    task_id = _make_task(
        auth_client, workspace_id
    )
    assert (
        auth_client.delete(
            f"/tasks/{task_id}"
        ).status_code
        == 204
    )
    assert (
        auth_client.get(
            f"/tasks/{task_id}"
        ).status_code
        == 404
    )
```

### `tests/test_workspaces.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_workspaces.py

def _me(client):
    """The id of the client's user."""
    return client.get("/users/me").json()["id"]

def test_creator_becomes_the_first_owner(
    auth_client,
):
    response = auth_client.post(
        "/workspaces", json={"name": "Acme"}
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Acme",
        "role": "owner",
    }
    members = auth_client.get(
        "/workspaces/1"
    ).json()["members"]
    assert [
        (m["user_id"], m["role"]) for m in members
    ] == [(_me(auth_client), "owner")]

def test_list_shows_only_my_workspaces(
    auth_client, make_client
):
    auth_client.post(
        "/workspaces", json={"name": "Acme"}
    )
    bob = make_client("bob@example.com", "Bob")
    assert bob.get("/workspaces").json() == []
    assert (
        len(auth_client.get("/workspaces").json())
        == 1
    )

def test_someone_elses_workspace_is_a_404(
    make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 404
    )

def test_owner_can_add_a_member(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    response = auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    assert response.status_code == 201
    assert response.json()["role"] == "member"
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 200
    )

def test_member_cannot_add_members(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    make_client("carol@example.com", "Carol")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    response = bob.post(
        url, json={"email": "carol@example.com"}
    )
    assert response.status_code == 403

def test_unknown_user_cannot_be_added(
    auth_client, workspace_id
):
    url = f"/workspaces/{workspace_id}/members"
    assert (
        auth_client.post(
            url,
            json={"email": "nobody@example.com"},
        ).status_code
        == 404
    )

def test_adding_a_member_twice_is_a_conflict(
    auth_client, make_client, workspace_id
):
    make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    assert (
        auth_client.post(
            url, json={"email": "bob@example.com"}
        ).status_code
        == 201
    )
    assert (
        auth_client.post(
            url, json={"email": "bob@example.com"}
        ).status_code
        == 409
    )

def test_last_owner_cannot_be_removed(
    auth_client, workspace_id
):
    members = (
        f"/workspaces/{workspace_id}/members"
    )
    url = f"{members}/{_me(auth_client)}"
    response = auth_client.delete(url)
    assert response.status_code == 409
    assert (
        response.json()["error"]["message"]
        == "A workspace needs at least one owner"
    )

def test_owner_can_remove_a_member(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(
        url, json={"email": "bob@example.com"}
    )
    response = auth_client.delete(
        f"{url}/{_me(bob)}"
    )
    assert response.status_code == 204
    assert (
        bob.get(
            f"/workspaces/{workspace_id}"
        ).status_code
        == 404
    )

def test_outsider_cannot_create_projects(
    make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    response = bob.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Intruder"},
    )
    assert response.status_code == 404
```

### `tests/test_errors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_errors.py

def test_not_found_uses_the_error_format(
    auth_client,
):
    response = auth_client.get("/projects/999")
    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Project not found",
        }
    }

def test_missing_token_uses_the_error_format(
    client,
):
    response = client.get("/users/me")
    assert response.status_code == 401
    assert response.json() == {
        "error": {
            "code": "unauthorized",
            "message": "Not authenticated",
        }
    }
    assert (
        response.headers["www-authenticate"]
        == "Bearer"
    )

def test_duplicate_email_uses_the_error_format(
    client,
):
    registration = {
        "email": "ana@example.com",
        "full_name": "Ana",
        "password": "s3cret-pass",
    }
    client.post(
        "/auth/register", json=registration
    )
    response = client.post(
        "/auth/register", json=registration
    )
    assert response.status_code == 409
    assert (
        response.json()["error"]["code"]
        == "conflict"
    )

def test_validation_errors_name_the_bad_field(
    auth_client, workspace_id
):
    response = auth_client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "ab"},
    )
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert (
        error["details"][0]["field"]
        == "body.name"
    )

def test_unknown_route_uses_the_error_format(
    client,
):
    response = client.get("/nowhere")
    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Not Found",
        }
    }
```

## Validate

```bash
source scripts/dev-users.sh && call $ANA GET /workspaces/99
```

Expected:

```text
{"error":{"code":"not_found","message":"Workspace not found"}}
404
```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-10/03-one-error-format/empty-name.json
```

Expected:

```text
{"error":{"code":"validation_error","message":"Request validation failed","details":[{"field":"body.name","message":"String should have at least 1 character"}]}}
422
```

```bash
curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/workspaces
```

Expected:

```text
{"error":{"code":"unauthorized","message":"Not authenticated"}}
401
```

```bash
curl -s -w '\n%{http_code}\n' -d username=ana@example.com -d password=wrong http://127.0.0.1:8000/auth/login
```

Expected:

```text
{"error":{"code":"unauthorized","message":"Incorrect email or password"}}
401
```

```bash
curl -s -w '\n%{http_code}\n' --json @practice/day-10/03-one-error-format/ana.json http://127.0.0.1:8000/auth/register
```

Expected:

```text
{"error":{"code":"conflict","message":"Email already registered"}}
409
```

```bash
source scripts/dev-users.sh && call $ANA GET /nowhere
```

Expected:

```text
{"error":{"code":"not_found","message":"Not Found"}}
404
```

```bash
python -m pytest -q
```

Expected:

```text
.................................................                        [100%]
49 passed in 3.50s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Register for Starlette's HTTPException, the one routing raises | `False` | `@app.exception_handler(HTTPException)` | `# path: fastapi-in-14-days/practice/day-10/03-one-error-format/class_bug.py`<br>`@app.exception_handler(StarletteHTTPException)` |
| A handler must pass the exception's headers on | `None` |  | `# path: fastapi-in-14-days/practice/day-10/03-one-error-format/headers_bug.py`<br>`headers=exc.headers,` |

## Exercise

**error_body** (`exercise_1_error_body.py`)

- Given: a code, a message, and maybe details
- Task: write error_body, and print it for not_found with Gone, and for validation_error with No and one detail for body.name
- Expected: `{'error': {'code': 'not_found', 'message': 'Gone'}} / {'error': {'code': 'validation_error', 'message': 'No', 'details': [{'field': 'body.name'}]}}` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-10/03-one-error-format/exercise_1_error_body.py
DETAIL = [{"field": "body.name"}]

def error_body(
    code: str, message: str, details=None
) -> dict:
    """The error format every answer uses."""
    error = {"code": code, "message": message}

    if details:
        error["details"] = details
    return {"error": error}

print(error_body("not_found", "Gone"))
bad = error_body("validation_error", "No", DETAIL)
print(bad)
```

</details>

## Recap

1. **Why is code separate from message? Who reads each?**
   Programs check the code, which never changes. People read the message, which may be reworded.
2. **Why didn't we have to change any route?**
   The handlers catch the exceptions the routes already raise, at the top.
3. **What breaks if headers equals exc dot headers is missing?**
   Four oh ones lose WWW authenticate, and clients aren't told how to log in.

## Try it

In slash docs, send an invalid project, and read the details list.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
