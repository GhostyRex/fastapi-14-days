# Day 10, Lecture 4: Errors nobody planned for

*FastAPI in 14 Days · Day 10 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Answer crashes with a 500 in the same shape, without details, and log the full error for yourself.

## Key ideas

- A catch-all handler for `Exception` answers 500 with `internal_error` and no details.
- A 500 never includes the exception's message: it may hold SQL or secrets.
- `logger.exception(...)` records the full error with its traceback, for us, not the client.
- An `IntegrityError` nobody caught becomes a 409 without SQL.
- `TestClient(app, raise_server_exceptions=False)` shows the client's view of a crash.

## Commands

```bash
mkdir -p practice/day-10/04-errors-nobody-planned-for
python practice/day-10/04-errors-nobody-planned-for/example_d10_l04_01.py
python practice/day-10/04-errors-nobody-planned-for/example_d10_l04_02.py
python practice/day-10/04-errors-nobody-planned-for/leak_bug.py
python practice/day-10/04-errors-nobody-planned-for/reraise_bug.py
python practice/day-10/04-errors-nobody-planned-for/exercise_1_logger.py
python -m pytest -q
```

## Examples

### `example_d10_l04_01.py`: a catch-all handler: a 500 in the same shape, with no details

```python
# path: fastapi-in-14-days/practice/day-10/04-errors-nobody-planned-for/example_d10_l04_01.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

app = FastAPI()

@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc):
    """A 500 that reveals nothing."""
    error = {"code": "internal_error"}
    error["message"] = "Internal server error"
    return JSONResponse(
        {"error": error}, status_code=500
    )

@app.get("/boom")
def boom() -> dict:
    """Crash, with a secret in the message."""
    raise RuntimeError("secret internal detail")

# raise_server_exceptions=False: get the 500 back.
client = TestClient(
    app, raise_server_exceptions=False
)
response = client.get("/boom")
print(response.status_code, response.json())
```

Output:

```text
500 {'error': {'code': 'internal_error', 'message': 'Internal server error'}}
```

Five hundred, internal error, and not a word about the secret. The client learns only that it's our fault.

### `example_d10_l04_02.py`: logger.exception records the full error for us, not the client

```python
# path: fastapi-in-14-days/practice/day-10/04-errors-nobody-planned-for/example_d10_l04_02.py
import logging
import sys

# basicConfig(...): where log lines go, and their form.
logging.basicConfig(
    stream=sys.stdout,
    format="%(levelname)s %(message)s",
)

# logging.getLogger(name): the logger called name.
logger = logging.getLogger("workbase")

try:
    raise RuntimeError("secret internal detail")
except RuntimeError:
    # logger.exception(msg): msg and the traceback.
    logger.exception(
        "Unhandled error on %s %s", "GET", "/boom"
    )
```

Output:

```text
ERROR Unhandled error on GET /boom
Traceback (most recent call last):
  File "practice/day-10/04-errors-nobody-planned-for/example_d10_l04_02.py", line 15, in <module>
    raise RuntimeError("secret internal detail")
RuntimeError: secret internal detail
```

error, unhandled error on get slash boom, then the whole traceback, ending with the secret. That's where it belongs: in the server's log, where you can read it.

## Workbase: what this lecture adds

### `app/core/errors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/errors.py
import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import (
    RequestValidationError,
)
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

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

    @app.exception_handler(IntegrityError)
    async def integrity_error(
        request: Request, exc: IntegrityError
    ):
        """A 409, without the SQL."""
        logger.warning(
            "Unhandled integrity error: %s", exc
        )
        return JSONResponse(
            error_body(
                "conflict",
                "The request conflicts with"
                " existing data",
            ),
            status_code=409,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(
        request: Request, exc: Exception
    ):
        """A 500 that reveals nothing."""
        logger.exception(
            "Unhandled error on %s %s",
            request.method,
            request.url.path,
        )
        return JSONResponse(
            error_body(
                "internal_error",
                "Internal server error",
            ),
            status_code=500,
        )
```

### `tests/test_errors.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_errors.py
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from app.main import app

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

def _call_temporary_route(handler):
    """Call a route added for this test only."""
    app.add_api_route("/__temporary", handler)

    try:
        return TestClient(
            app, raise_server_exceptions=False
        ).get("/__temporary")
    finally:
        app.router.routes.pop()

def test_integrity_error_is_a_409_without_sql():
    def handler():
        """Fail like a duplicate insert."""
        raise IntegrityError(
            "INSERT INTO secret_table",
            {},
            Exception("UNIQUE failed: secret.x"),
        )
    response = _call_temporary_route(handler)
    assert response.status_code == 409
    assert (
        response.json()["error"]["code"]
        == "conflict"
    )
    assert "secret" not in response.text

def test_crash_is_a_500_without_details():
    def handler():
        """Fail with a secret message."""
        raise RuntimeError(
            "secret internal detail"
        )
    response = _call_temporary_route(handler)
    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "internal_error",
            "message": "Internal server error",
        }
    }
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
...................................................                      [100%]
51 passed in 3.55s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A 500 never includes the exception's message | `True` | `error["message"] = str(exc)` | `# path: fastapi-in-14-days/practice/day-10/04-errors-nobody-planned-for/leak_bug.py`<br>`error["message"] = "Internal server error"` |
| Raise_server_exceptions=False, to see the client's view of a crash | `RuntimeError: secret internal detail` | `client = TestClient(app)` | `# path: fastapi-in-14-days/practice/day-10/04-errors-nobody-planned-for/reraise_bug.py`<br>`client = TestClient(`<br>`app, raise_server_exceptions=False`<br>`)` |

## Exercise

**Warn about stock** (`exercise_1_logger.py`)

- Given: a logger named shop
- Task: log the warning Low stock: %s with apples to standard output, formatted as the level name, a colon, and the message
- Expected: `WARNING: Low stock: apples` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-10/04-errors-nobody-planned-for/exercise_1_logger.py
import logging
import sys

logging.basicConfig(
    stream=sys.stdout,
    format="%(levelname)s: %(message)s",
)
logger = logging.getLogger("shop")

# logger.warning(msg, arg): a warning, arg put in msg.
logger.warning("Low stock: %s", "apples")
```

</details>

## Recap

1. **Why must a five hundred never include the exception message?**
   It can reveal internals: paths, SQL, data. It's no help to the client anyway.
2. **Where does the real error go?**
   To the server's log, with its traceback.
3. **Which code when the user is logged in but not allowed, and which when they mustn't learn it exists?**
   Four oh three, and four oh four.

## Try it

Change the five hundred test's expected message, run the tests, and watch it fail. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
