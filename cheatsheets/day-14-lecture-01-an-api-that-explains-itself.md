# Day 14, Lecture 1: An API that explains itself

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Make `/docs` explain the API: a description, a sentence per tag, summaries on endpoints and examples on schemas.

## Key ideas

- `FastAPI(description=..., openapi_tags=[{"name": ..., "description": ...}])` fills the top of the docs.
- A tag needs the key `name`, in lowercase.
- `@router.post(..., summary=..., description=..., responses={409: {...}})` explains one endpoint.
- `model_config = ConfigDict(json_schema_extra={"examples": [...]})` pre-fills Try it out.
- `examples` is a list, under the key `examples`; the singular `example` is the old style.

## Commands

```bash
mkdir -p practice/day-14/01-an-api-that-explains-itself
python practice/day-14/01-an-api-that-explains-itself/example_d14_l01_01.py
python practice/day-14/01-an-api-that-explains-itself/example_d14_l01_02.py
python practice/day-14/01-an-api-that-explains-itself/tag_bug.py
python practice/day-14/01-an-api-that-explains-itself/example_bug.py
python practice/day-14/01-an-api-that-explains-itself/exercise_1_summary.py
PYTHONPATH=. python practice/day-14/01-an-api-that-explains-itself/show_docs.py
uvicorn app.main:app --reload
```

## Examples

### `example_d14_l01_01.py`: description and openapi_tags: the top of the docs page

```python
# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/example_d14_l01_01.py
from fastapi import FastAPI

TAGS = [
    {"name": "items", "description": "For sale."},
]

# FastAPI(description=d, openapi_tags=t): docs text.
app = FastAPI(
    description="A tiny shop.", openapi_tags=TAGS
)

@app.get("/items", tags=["items"])
def list_items() -> list:
    """Every item."""
    return []

schema = app.openapi()
print(schema["info"]["description"])
print(schema["tags"])
```

Output:

```text
A tiny shop.
[{'name': 'items', 'description': 'For sale.'}]
```

A tiny shop, then the items tag with its description. The docs page draws exactly this, so this is where its text comes from.

### `example_d14_l01_02.py`: summary on the route, examples on the schema

```python
# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/example_d14_l01_02.py
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict

class ItemCreate(BaseModel):
    """What a client sends to add an item."""
    # json_schema_extra: more keys for the schema.
    model_config = ConfigDict(json_schema_extra={
        "examples": [{"name": "Pen"}]
    })
    name: str
app = FastAPI()

# summary="..." is the endpoint's title on /docs:
@app.post("/items", summary="Add an item")
def add(data: ItemCreate) -> dict:
    """Pretend to add the item."""
    return {}

schema = app.openapi()
post = schema["paths"]["/items"]["post"]
print(post["summary"])
schemas = schema["components"]["schemas"]
print(schemas["ItemCreate"]["examples"])
```

Output:

```text
Add an item
[{'name': 'Pen'}]
```

Add an item, and the example pen. Try it out on that endpoint starts with the pen filled in.

## Workbase: what this lecture adds

### `show_docs.py`: reads the docs' schema

```python
# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/show_docs.py
from app.main import app

schema = app.openapi()
print(schema["info"]["description"][:25])
print([tag["name"] for tag in schema["tags"]])
register = schema["paths"]["/auth/register"]
print(register["post"]["summary"])
schemas = schema["components"]["schemas"]
example = schemas["UserCreate"]["examples"][0]
print(example["email"])
```

### `app/core/docs.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/docs.py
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

### `app/routers/auth.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/auth.py
from typing import Annotated
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import (
    OAuth2PasswordRequestForm,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.dependencies import DbSession
from app.models.user import User
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserRead,
    summary="Register a new user",
    description=(
        "Creates an account. The email is stored"
        " in lowercase and the password only as a"
        " hash."
    ),
    # responses={code: {...}} documents other answers.
    responses={
        409: {
            "description": (
                "That email is already registered"
            )
        }
    },
)

def register(data: UserCreate, db: DbSession):
    """Create a user, or answer 409."""
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(
            data.password
        ),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        ) from None
    db.refresh(user)
    return user

@router.post(
    "/login",

    response_model=Token,
    summary="Log in and get an access token",
    description=(
        "Send your email as `username`, with your"
        " password, as a form. Use the token as"
        " `Authorization: Bearer <token>`."
    ),
    responses={
        401: {
            "description": (
                "Wrong email or password"
            )
        }
    },
)
def login(
    form: Annotated[
        OAuth2PasswordRequestForm, Depends()
    ],
    db: DbSession,
):
    """Give a token, or answer 401."""
    user = db.scalars(
        select(User).where(
            User.email == form.username.lower()
        )
    ).first()
    password_ok = verify_password(
        form.password,
        (
            user.hashed_password

            if user
            else DUMMY_HASH
        ),
    )

    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )
    return Token(
        access_token=create_access_token(user.id)
    )
```

### `app/schemas/user.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/user.py
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

class UserCreate(BaseModel):
    """What a client sends to register."""
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{
                "email": "ana@example.com",
                "full_name": "Ana Silva",
                "password": "s3cret-pass",
            }]
        }
    )
    email: EmailStr
    full_name: str = Field(
        min_length=1, max_length=100
    )
    password: str = Field(
        min_length=1, max_length=128
    )
    # field_validator(name) runs on that field's value:
    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """Store the email in lower case."""
        return value.lower()

class UserUpdate(BaseModel):
    """What users may change about themselves."""
    full_name: str = Field(
        default=None, min_length=1, max_length=100
    )

class UserRead(BaseModel):
    """What a client sees of a user."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    email: str
    full_name: str
```

## Validate

```bash
PYTHONPATH=. python practice/day-14/01-an-api-that-explains-itself/show_docs.py
```

Expected:

```text
Workbase is a small proje
['auth', 'users', 'workspaces', 'projects', 'tasks', 'comments', 'activity', 'health']
Register a new user
ana@example.com
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A tag needs the key name, in lowercase | `    For further information visit https://errors.pydantic.dev/2.14/v/missing` | `{"Name": "items", "description": "For sale."},` | `# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/tag_bug.py`<br>`{"name": "items", "description": "For sale."},` |
| Examples is a list, under the key examples | `KeyError: 'examples'` | `"example": {"name": "Pen"}` | `# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/example_bug.py`<br>`"examples": [{"name": "Pen"}]` |

## Exercise

**A summary** (`exercise_1_summary.py`)

- Given: a GET /ping route
- Task: give it the summary Ping the server, and print the summary from the OpenAPI schema
- Expected: `Ping the server` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-14/01-an-api-that-explains-itself/exercise_1_summary.py
from fastapi import FastAPI

app = FastAPI()

@app.get("/ping", summary="Ping the server")
def ping() -> dict:
    """Answer with an empty object."""
    return {}

ping_docs = app.openapi()["paths"]["/ping"]["get"]
print(ping_docs["summary"])
```

</details>

## Recap

1. **Where does the text on slash docs come from? Which files would you edit to change it?**
   From the code: docs dot py for the description and tags, the decorators for summaries, and the schemas for examples.
2. **Why give examples on request schemas?**
   So Try it out starts with a realistic request, not empty strings.
3. **Who reads your API docs?**
   Anyone who calls the API: front-end developers, teammates, and you, later.

## Try it

Change health's summary, and find the change in slash docs.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
