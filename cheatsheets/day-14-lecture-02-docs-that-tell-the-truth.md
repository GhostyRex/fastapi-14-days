# Day 14, Lecture 2: Docs that tell the truth, and tests that keep them honest

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Make the docs show the real error format, and test that the docs stay complete.

## Key ideas

- Wrap `app.openapi`: keep the original function, change one piece of its schema, store the wrapper.
- `app.openapi` must be the function, not its result: no brackets.
- A generator over `schema["paths"]` yields every operation, skipping keys that aren't methods.
- `used <= documented` tests "is a subset": every tag in use is documented.
- Docs tests check that something is there, not that the words are helpful.

## Commands

```bash
mkdir -p practice/day-14/02-docs-that-tell-the-truth
uvicorn app.main:app --reload
python practice/day-14/02-docs-that-tell-the-truth/example_d14_l02_01.py
python practice/day-14/02-docs-that-tell-the-truth/example_d14_l02_02.py
python practice/day-14/02-docs-that-tell-the-truth/subset_bug.py
python practice/day-14/02-docs-that-tell-the-truth/call_bug.py
python practice/day-14/02-docs-that-tell-the-truth/exercise_1_operations.py
PYTHONPATH=. python practice/day-14/02-docs-that-tell-the-truth/check_422.py
python -m pytest -q
```

## Examples

### `example_d14_l02_01.py`: replace a schema FastAPI publishes, by wrapping app.openapi

```python
# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/example_d14_l02_01.py
from fastapi import FastAPI
from pydantic import BaseModel

ERROR = {
    "type": "object",
    "properties": {"error": {"type": "object"}},
}
app = FastAPI()

class Item(BaseModel):
    """An item to add."""
    name: str

@app.post("/items")
def add(data: Item) -> dict:
    """Pretend to add the item."""
    return {}

def props() -> list:
    """The documented fields of a 422."""
    schema = app.openapi()
    schemas = schema["components"]["schemas"]
    error = schemas["HTTPValidationError"]
    return sorted(error["properties"])

print(props())
original = app.openapi

def custom_openapi():
    """The schema, with our 422 error format."""
    schema = original()
    schemas = schema["components"]["schemas"]
    schemas["HTTPValidationError"] = ERROR
    return schema

# Store the function itself: FastAPI calls it.
app.openapi = custom_openapi
print(props())  # ['error']
```

Output:

```text
['detail']
['error']
```

detail, then error. We keep FastAPI's schema, and replace one piece of it.

### `example_d14_l02_02.py`: a generator that yields every operation

```python
# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/example_d14_l02_02.py
METHODS = {
    "get", "post", "put", "patch", "delete"
}
paths = {
    "/tasks": {
        "get": {"tags": ["tasks"]},
        "post": {"tags": ["tasks"]},
        "parameters": [],
    }
}

def operations(paths: dict):
    """Yield each path and method."""

    for path, item in paths.items():
        for method, operation in item.items():
            if method in METHODS:
                yield path, method

print(list(operations(paths)))
```

Output:

```text
[('/tasks', 'get'), ('/tasks', 'post')]
```

Get and post on slash tasks. parameters was skipped. Workbase's tests loop over every operation this way.

## Workbase: what this lecture adds

### `check_422.py`: reads the documented 422

```python
# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/check_422.py
from app.main import app

schemas = app.openapi()["components"]["schemas"]
error = schemas["HTTPValidationError"]
print(sorted(error["properties"]))
```

### `app/core/docs.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/docs.py
from fastapi import FastAPI

# Markdown: **bold** and `code` show on /docs.
DESCRIPTION = (
    "Workbase is a small project and task"
    " management API: users, workspaces with"
    " roles, projects, tasks and comments.\n\n"
    "**How to try it:** register with"
    " `POST /auth/register`, log in with"
    " `POST /auth/login`, then click"
    " **Authorize** and enter your email and"
    " password. Every endpoint except"
    " `/health`, registration and login needs"
    " a token.\n"
)
OPENAPI_TAGS = [
    {
        "name": "auth",
        "description": (
            "Register and log in. With `/health`,"
            " the only public endpoints."
        ),
    },
    {
        "name": "users",
        "description": (
            "The logged-in user's own profile."
        ),
    },
    {
        "name": "workspaces",
        "description": (
            "Workspaces, their members and roles."
            " Only members can see a workspace."
        ),
    },
    {
        "name": "projects",
        "description": (
            "Projects inside a workspace."
        ),
    },
    {
        "name": "tasks",
        "description": (
            "Tasks inside a project, with"
            " filtering, sorting and pagination."
        ),
    },
    {
        "name": "comments",
        "description": "Discussion on a task.",
    },
    {
        "name": "activity",
        "description": (
            "A workspace's activity log, newest"
            " first."
        ),
    },
    {
        "name": "health",
        "description": "Is the service up?",
    },
]
# The shape of every error this API returns (see app/core/errors.py).
ERROR_SCHEMA = {
    "title": "ErrorResponse",
    "type": "object",
    "properties": {
        "error": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "examples": [
                        "validation_error"
                    ],
                },
                "message": {
                    "type": "string",
                    "examples": [
                        "Request validation"
                        " failed"
                    ],
                },
                "details": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {
                                "type": "string"
                            },
                            "message": {
                                "type": "string"
                            },
                        },
                    },
                },
            },
            "required": ["code", "message"],
        }
    },
    "required": ["error"],
}

def customize_openapi(app: FastAPI) -> None:
    """Document the real 422 error format."""
    original = app.openapi

    def custom_openapi():
        """FastAPI's schema, with our 422."""
        schema = original()
        # d.get(key, default): default if key is missing.
        schemas = schema.get(
            "components", {}
        ).get("schemas", {})

        if "HTTPValidationError" in schemas:
            schemas["HTTPValidationError"] = (
                ERROR_SCHEMA
            )
        return schema
    app.openapi = custom_openapi
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.core.cors import add_cors
from app.core.docs import (
    DESCRIPTION,
    OPENAPI_TAGS,
    customize_openapi,
)
from app.core.errors import (
    register_error_handlers,
)
from app.core.logging_config import (
    add_request_logging,
    configure_logging,
)
from app.dependencies import get_current_user
from app.routers import (
    activity,
    auth,
    comments,
    projects,
    tasks,
    users,
    workspaces,
)

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
)
register_error_handlers(app)
customize_openapi(app)
add_request_logging(app)
add_cors(app, settings.cors_origins)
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
app.include_router(
    activity.router, dependencies=protected
)


@app.get(
    "/health",
    tags=["health"],
    summary="Health check",
)
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

### `tests/test_openapi.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_openapi.py
METHODS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
}

def _schema(client):
    """The app's OpenAPI schema."""
    return client.get("/openapi.json").json()

def _operations(schema):
    """Yield path, method and operation."""

    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if method in METHODS:
                yield path, method, operation

def test_the_api_is_described(client):
    assert (
        "Workbase"
        in _schema(client)["info"]["description"]
    )

def test_every_endpoint_has_a_tag(client):
    for path, method, operation in _operations(
        _schema(client)
    ):
        assert operation.get(
            "tags"
        ), f"{method.upper()} {path} has no tag"

def test_every_tag_in_use_is_documented(client):
    schema = _schema(client)
    # {x for x in items} builds a set: no repeats.
    documented = {
        tag["name"] for tag in schema["tags"]
    }
    used = {
        tag

        for _, _, operation in _operations(schema)

        for tag in operation["tags"]
    }
    # a <= b: every item of a is also in b.
    assert used <= documented

def test_the_422_docs_match_the_real_error_format(
    client,
):
    error = _schema(client)["components"][
        "schemas"
    ]["HTTPValidationError"]
    assert list(error["properties"]) == ["error"]

def test_registration_has_an_example(client):
    user_create = _schema(client)["components"][
        "schemas"
    ]["UserCreate"]
    assert (
        user_create["examples"][0]["email"]
        == "ana@example.com"
    )
```

## Validate

```bash
PYTHONPATH=. python practice/day-14/02-docs-that-tell-the-truth/check_422.py
```

Expected:

```text
['error']
```

```bash
python -m pytest -q
```

Expected:

```text
........................................................................ [ 72%]
...........................                                              [100%]
99 passed in 3.48s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| <= tests 'is a subset': every used tag is documented | `exit code 1` | `assert used == documented` | `# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/subset_bug.py`<br>`assert used <= documented` |
| App.openapi must be the function, not its result | `TypeError: 'dict' object is not callable` | `app.openapi = custom_openapi()` | `# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/call_bug.py`<br>`app.openapi = custom_openapi` |

## Exercise

**Every operation** (`exercise_1_operations.py`)

- Given: a paths dictionary with get and post on /tasks, and a parameters key
- Task: write a generator that yields (path, method) for each HTTP method, and print the list
- Expected: `[('/tasks', 'get'), ('/tasks', 'post')]` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-14/02-docs-that-tell-the-truth/exercise_1_operations.py
METHODS = {
    "get", "post", "put", "patch", "delete"
}
item = {"get": {}, "post": {}, "parameters": []}
paths = {"/tasks": item}

def operations(paths: dict):
    """Yield each path and method."""

    for path, item in paths.items():
        for method in item:
            if method in METHODS:
                yield path, method

print(list(operations(paths)))
```

</details>

## Recap

1. **Why is a wrong doc worse than a missing doc?**
   People trust it, and build the wrong thing.
2. **How does test every tag in use is documented catch a forgotten tag?**
   A new router's tag would be used but not documented, so it isn't in the subset.
3. **What's the weakness of tests like these?**
   They check that something is there, not that the words are right or helpful.

## Try it

Give one endpoint the tag misc without declaring it, and see which test fails. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
