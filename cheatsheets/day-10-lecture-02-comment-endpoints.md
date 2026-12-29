# Day 10, Lecture 2: Comment endpoints, and never trusting the request body

*FastAPI in 14 Days · Day 10 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Post and list comments, taking the author from the token and never from the request body.

## Key ideas

- Fields the schema doesn't declare are dropped silently.
- `model_config = ConfigDict(extra="forbid")` rejects unknown fields with a 422 instead.
- The author always comes from the token (`CurrentUser`), never from the body.
- Comments are listed oldest first.
- A router does nothing until the app includes it.

## Commands

```bash
mkdir -p practice/day-10/02-comment-endpoints
python practice/day-10/02-comment-endpoints/example_d10_l02_01.py
python practice/day-10/02-comment-endpoints/example_d10_l02_02.py
python practice/day-10/02-comment-endpoints/author_bug.py
python practice/day-10/02-comment-endpoints/include_bug.py
python practice/day-10/02-comment-endpoints/exercise_1_comment_schema.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-10/02-comment-endpoints/acme.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-10/02-comment-endpoints/bob.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-10/02-comment-endpoints/alpha.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-10/02-comment-endpoints/one.json > /dev/null
source scripts/dev-users.sh && call $BOB POST /tasks/1/comments @practice/day-10/02-comment-endpoints/looks-good.json
source scripts/dev-users.sh && call $ANA GET /tasks/1/comments
source scripts/dev-users.sh && call $CAROL GET /tasks/1/comments
source scripts/dev-users.sh && call $BOB POST /tasks/1/comments @practice/day-10/02-comment-endpoints/empty.json
```

## Examples

### `example_d10_l02_01.py`: fields the schema doesn't declare are dropped

```python
# path: fastapi-in-14-days/practice/day-10/02-comment-endpoints/example_d10_l02_01.py
from pydantic import BaseModel, Field

class CommentCreate(BaseModel):
    """What a client sends to comment."""
    body: str = Field(
        min_length=1, max_length=2000
    )

sent = {"body": "Looks good", "author_id": 1}
data = CommentCreate(**sent)
print(data.model_dump())
```

Output:

```text
{'body': 'Looks good'}
```

Just the body. The author id never reaches our code, so nobody can pretend to be someone else. The route takes the author from the token.

### `example_d10_l02_02.py`: extra='forbid' rejects unknown fields instead

```python
# path: fastapi-in-14-days/practice/day-10/02-comment-endpoints/example_d10_l02_02.py
from pydantic import BaseModel, ConfigDict
from pydantic import ValidationError

class Strict(BaseModel):
    """A model that refuses extra fields."""
    # extra="forbid" rejects fields it doesn't know.
    model_config = ConfigDict(extra="forbid")
    body: str

try:
    Strict(body="Looks good", author_id=1)
except ValidationError as error:
    print(error.errors()[0]["type"])
```

Output:

```text
extra_forbidden
```

extra forbidden. Both choices are safe. Workbase ignores extras, which is the default and kinder to clients that send more than needed.

## Workbase: what this lecture adds

### `acme.json`: a request body

```json
{"name": "Acme"}
```

### `bob.json`: a request body

```json
{"email": "bob@example.com"}
```

### `alpha.json`: a request body

```json
{"name": "Alpha"}
```

### `one.json`: a request body

```json
{"title": "One"}
```

### `looks-good.json`: a request body

```json
{"body": "Looks good", "author_id": 1}
```

### `empty.json`: a request body

```json
{"body": ""}
```

### `app/schemas/comment.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/comment.py
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class CommentCreate(BaseModel):
    """What a client sends to comment."""
    body: str = Field(
        min_length=1, max_length=2000
    )

class CommentRead(BaseModel):
    """What a client sees of a comment."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime
```

### `app/routers/comments.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/comments.py
from fastapi import APIRouter, status
from sqlalchemy import select
from app.dependencies import (
    CurrentUser,
    DbSession,
    TaskDep,
)
from app.models.comment import Comment
from app.schemas.comment import (
    CommentCreate,
    CommentRead,
)

router = APIRouter(tags=["comments"])

@router.post(
    "/tasks/{task_id}/comments",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentRead,
)

def create_comment(
    data: CommentCreate,
    task: TaskDep,
    user: CurrentUser,
    db: DbSession,
):
    """Add a comment, by the logged-in user."""
    comment = Comment(
        task_id=task.id,
        author_id=user.id,
        body=data.body,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment

@router.get(
    "/tasks/{task_id}/comments",
    response_model=list[CommentRead],
)

def list_comments(task: TaskDep, db: DbSession):
    """Give a task's comments, oldest first."""
    return db.scalars(
        select(Comment)
        .where(Comment.task_id == task.id)
        .order_by(Comment.id)
    ).all()
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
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

## Validate

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-10/02-comment-endpoints/acme.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-10/02-comment-endpoints/bob.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/projects @practice/day-10/02-comment-endpoints/alpha.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-10/02-comment-endpoints/one.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $BOB POST /tasks/1/comments @practice/day-10/02-comment-endpoints/looks-good.json
```

Expected:

```text
{"id":1,"task_id":1,"author_id":2,"body":"Looks good","created_at":"2026-12-29T13:26:45"}
201
```

```bash
source scripts/dev-users.sh && call $ANA GET /tasks/1/comments
```

Expected:

```text
[{"id":1,"task_id":1,"author_id":2,"body":"Looks good","created_at":"2026-12-29T13:26:45"}]
200
```

```bash
source scripts/dev-users.sh && call $CAROL GET /tasks/1/comments
```

Expected:

```text
{"detail":"Task not found"}
404
```

```bash
source scripts/dev-users.sh && call $BOB POST /tasks/1/comments @practice/day-10/02-comment-endpoints/empty.json
```

Expected:

```text
{"detail":[{"type":"string_too_short","loc":["body","body"],"msg":"String should have at least 1 character","input":"","ctx":{"min_length":1}}]}
422
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The author always comes from the token, never the body | `1` | `author = data.author_id or user_id` | `# path: fastapi-in-14-days/practice/day-10/02-comment-endpoints/author_bug.py`<br>`author = user_id` |
| A router does nothing until the app includes it | `404` |  | `# path: fastapi-in-14-days/practice/day-10/02-comment-endpoints/include_bug.py`<br>`app.include_router(router)` |

## Exercise

**Only the body** (`exercise_1_comment_schema.py`)

- Given: comments of 1 to 20 characters
- Task: write CommentCreate, print model_dump for a body Hi with an author_id of 1, and whether an empty body is rejected
- Expected: `{'body': 'Hi'} / True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-10/02-comment-endpoints/exercise_1_comment_schema.py
from pydantic import BaseModel, Field
from pydantic import ValidationError

class CommentCreate(BaseModel):
    """What a client sends to comment."""
    body: str = Field(min_length=1, max_length=20)

data = CommentCreate(body="Hi", author_id=1)
print(data.model_dump())

try:
    CommentCreate(body="")
    print(False)
except ValidationError:
    print(True)
```

</details>

## Recap

1. **Why doesn't the schema have an author id field?**
   So a client can't choose the author. It comes from the token.
2. **Why does Carol get four oh four and not four oh three?**
   She isn't a member, so task dep doesn't find the task at all.
3. **What would happen if CommentCreate did have author id?**
   Unless the route ignored it, anyone could post as anyone.

## Try it

List the comments as Bob, and look at created at. You never sent it. Who filled it in?

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
