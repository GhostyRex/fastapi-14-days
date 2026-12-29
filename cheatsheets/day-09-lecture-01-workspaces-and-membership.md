# Day 9, Lecture 1: Workspaces, and a dependency that checks membership

*FastAPI in 14 Days · Day 9 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Add workspaces and a dependency that lets only members in, answering 404 to everyone else.

## Key ideas

- `class Role(StrEnum)`: `owner` and `member`, values that behave like strings.
- Creating a workspace saves the creator's owner membership in the same commit.
- `get_membership` answers 404 to outsiders, the same as for a workspace that doesn't exist.
- `MemberDep` gives a route the user's membership, with its role.
- `scripts/dev-users.sh` registers Ana, Bob and Carol and gives `call <token> <METHOD> <path> [body]`.

## Commands

```bash
mkdir -p practice/day-09/01-workspaces-and-membership
python practice/day-09/01-workspaces-and-membership/example_d09_l01_01.py
python practice/day-09/01-workspaces-and-membership/example_d09_l01_02.py
mkdir -p scripts
python practice/day-09/01-workspaces-and-membership/reveal_bug.py
python practice/day-09/01-workspaces-and-membership/owner_bug.py
python practice/day-09/01-workspaces-and-membership/exercise_1_is_member.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/01-workspaces-and-membership/acme.json
source scripts/dev-users.sh && call $ANA GET /workspaces
source scripts/dev-users.sh && call $BOB GET /workspaces
source scripts/dev-users.sh && call $BOB GET /workspaces/1
source scripts/dev-users.sh && call $ANA GET /workspaces/1
```

## Examples

### `example_d09_l01_01.py`: StrEnum: a fixed set of values that behave like strings

```python
# path: fastapi-in-14-days/practice/day-09/01-workspaces-and-membership/example_d09_l01_01.py
from enum import StrEnum

class Role(StrEnum):
    """The roles a member can have."""
    owner = "owner"
    member = "member"

print(Role.owner)
print(Role.owner == "owner")

# role.value: the string a member stands for.
print([role.value for role in Role])
```

Output:

```text
owner
True
['owner', 'member']
```

owner, True, and the list owner, member. It prints and compares like a string, so it goes into JSON and the database as is, but pydantic only accepts those two values.

### `example_d09_l01_02.py`: a membership dependency that answers 404 to outsiders

```python
# path: fastapi-in-14-days/practice/day-09/01-workspaces-and-membership/example_d09_l01_02.py
from typing import Annotated
from fastapi import Depends, FastAPI, Header
from fastapi import HTTPException
from fastapi.testclient import TestClient

members = {1: {"ana"}}
User = Annotated[str, Header()]

def get_membership(
    workspace_id: int, user: User
) -> str:
    """The user, if they're a member; else 404."""
    workspace = members.get(workspace_id, set())

    if user not in workspace:
        detail = "Workspace not found"
        raise HTTPException(404, detail)
    return user

app = FastAPI()
Member = Annotated[str, Depends(get_membership)]

@app.get("/workspaces/{workspace_id}")
def read(user: Member) -> dict:
    """Say who the member is."""
    return {"member": user}

client = TestClient(app)
tries = [("ana", 1), ("bob", 1), ("bob", 2)]

for user, workspace in tries:
    url = f"/workspaces/{workspace}"
    headers = {"user": user}
    answer = client.get(url, headers=headers)
    print(answer.status_code)
```

Output:

```text
200
404
404
```

Two hundred, four oh four, four oh four. Bob can't tell Ana's workspace from one that doesn't exist. A four oh three would say: it's here, but not for you.

## Workbase: what this lecture adds

### `acme.json`: a workspace called Acme

```json
{"name": "Acme"}
```

### `app/schemas/workspace.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/workspace.py
from enum import StrEnum
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
)

class Role(StrEnum):
    """The roles a member can have."""
    owner = "owner"
    member = "member"

class WorkspaceCreate(BaseModel):
    """What a client sends for a workspace."""
    name: str = Field(
        min_length=1, max_length=100
    )

class MemberAdd(BaseModel):
    """Who to add to a workspace, and as what."""
    email: EmailStr
    role: Role = Role.member

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """Store the email in lower case."""
        return value.lower()

class MemberRead(BaseModel):
    """What a client sees of a member."""
    user_id: int
    email: str
    full_name: str
    role: Role

class WorkspaceRead(BaseModel):
    """What a client sees of a workspace."""
    id: int
    name: str
    # The role of the user who is asking.
    role: Role

class WorkspaceDetail(WorkspaceRead):
    """A workspace, with its members."""
    members: list[MemberRead]
```

### `app/dependencies.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/dependencies.py
from typing import Annotated
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.membership import Membership
from app.models.project import Project
from app.models.user import User

DbSession = Annotated[Session, Depends(get_db)]
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)

def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """The user the token names, or a 401."""
    user_id = decode_access_token(token)
    user = (
        db.get(User, user_id)

        if user_id is not None
        else None
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail=(
                "Could not validate credentials"
            ),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )
    return user
CurrentUser = Annotated[
    User, Depends(get_current_user)
]

def get_membership(
    workspace_id: int,
    user: CurrentUser,
    db: DbSession,
) -> Membership:
    """The user's membership, or a 404."""
    membership = db.scalars(
        select(Membership).where(
            Membership.workspace_id
            == workspace_id,
            Membership.user_id == user.id,
        )
    ).first()

    if membership is None:
        # 404, not 403: do not reveal that someone else's workspace exists.
        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )
    return membership
MemberDep = Annotated[
    Membership, Depends(get_membership)
]

def get_project_or_404(
    project_id: int, db: DbSession
) -> Project:
    """The project in the path, or a 404."""
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project
ProjectDep = Annotated[
    Project, Depends(get_project_or_404)
]
```

### `app/routers/workspaces.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/workspaces.py
from fastapi import APIRouter, status
from sqlalchemy import select
from app.dependencies import (
    CurrentUser,
    DbSession,
    MemberDep,
)
from app.models.membership import Membership
from app.models.workspace import Workspace
from app.schemas.workspace import (
    MemberRead,
    Role,
    WorkspaceCreate,
    WorkspaceDetail,
    WorkspaceRead,
)

router = APIRouter(
    prefix="/workspaces", tags=["workspaces"]
)

def _member_read(
    membership: Membership,
) -> MemberRead:
    """A member, as the client sees one."""
    user = membership.user
    return MemberRead(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=membership.role,
    )

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=WorkspaceRead,
)

def create_workspace(
    data: WorkspaceCreate,
    user: CurrentUser,
    db: DbSession,
):
    """Create a workspace; its creator owns it."""
    workspace = Workspace(
        name=data.name, created_by=user.id
    )
    workspace.memberships.append(
        Membership(
            user_id=user.id, role=Role.owner
        )
    )
    db.add(workspace)
    db.commit()
    return {
        "id": workspace.id,
        "name": workspace.name,
        "role": Role.owner,
    }

@router.get(
    "", response_model=list[WorkspaceRead]
)

def list_workspaces(
    user: CurrentUser, db: DbSession
):
    """Give the user's workspaces, with roles."""
    # execute(select(A, B)) gives rows of (a, b).
    rows = db.execute(
        select(Workspace, Membership.role)
        # join(Other, condition) pairs rows that match.
        .join(
            Membership,
            Membership.workspace_id
            == Workspace.id,
        )
        .where(Membership.user_id == user.id)
        .order_by(Workspace.id)
    ).all()
    return [
        {"id": w.id, "name": w.name, "role": role}

        for w, role in rows
    ]

@router.get(
    "/{workspace_id}",
    response_model=WorkspaceDetail,
)

def get_workspace(membership: MemberDep):
    """Give one workspace, with its members."""
    workspace = membership.workspace
    # sorted(x, key=lambda m: m.id) orders x by id.
    members = sorted(
        workspace.memberships, key=lambda m: m.id
    )
    return {
        "id": workspace.id,
        "name": workspace.name,
        "role": membership.role,
        "members": [
            _member_read(m) for m in members
        ],
    }
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import Depends, FastAPI
from app.core.config import settings
from app.dependencies import get_current_user
from app.routers import (
    auth,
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


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

### `scripts/dev-users.sh`: as it stands at the end of this lecture

```bash
# path: fastapi-in-14-days/scripts/dev-users.sh
# Usage: source scripts/dev-users.sh
# Registers ana, bob and carol (if they do not exist yet), logs them in, and sets $ANA, $BOB and $CAROL.
# On an empty database they get ids 1, 2 and 3.
# ${VAR:-x} is VAR, or x when VAR is unset.
BASE=${BASE:-http://127.0.0.1:8000}
JSON="Content-Type: application/json"
PASSWORD="s3cret-pass"

for who in ana bob carol; do
  user="{\"email\": \"$who@example.com\","
  user="$user \"full_name\": \"$who\","
  user="$user \"password\": \"$PASSWORD\"}"
  url="$BASE/auth/register"
  curl -so /dev/null -H "$JSON" -d "$user" "$url"
done
# login <name> prints that user's access token:
login() {
  local form="username=$1@example.com"
  form="$form&password=$PASSWORD"
  curl -s -d "$form" "$BASE/auth/login" |
    python -c '
import sys, json
print(json.load(sys.stdin)["access_token"])'
}
# $(cmd) is what cmd prints.
ANA=$(login ana)
BOB=$(login bob)
CAROL=$(login carol)
# Usage: call <token> <METHOD> <path> [json-body]
# Prints the response body, then the HTTP status code on its own line:
call() {
  # local: a variable only this function sees.
  local token=$1 method=$2 path=$3 body=${4:-}
  # args=(...) is a list; "${args[@]}" spreads it.
  local args=(-s -w "\n%{http_code}\n")
  args+=(-X "$method")
  args+=(-H "Authorization: Bearer $token")

  if [ -n "$body" ]; then
    args+=(-H "$JSON" -d "$body")
  fi
  curl "${args[@]}" "$BASE$path"
}
```

## Validate

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/01-workspaces-and-membership/acme.json
```

Expected:

```text
{"id":1,"name":"Acme","role":"owner"}
201
```

```bash
source scripts/dev-users.sh && call $ANA GET /workspaces
```

Expected:

```text
[{"id":1,"name":"Acme","role":"owner"}]
200
```

```bash
source scripts/dev-users.sh && call $BOB GET /workspaces
```

Expected:

```text
[]
200
```

```bash
source scripts/dev-users.sh && call $BOB GET /workspaces/1
```

Expected:

```text
{"detail":"Workspace not found"}
404
```

```bash
source scripts/dev-users.sh && call $ANA GET /workspaces/1
```

Expected:

```text
{"id":1,"name":"Acme","role":"owner","members":[{"user_id":1,"email":"ana@example.com","full_name":"ana","role":"owner"}]}
200
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| An outsider gets the same 404 whether or not the workspace exists | `True` | `raise HTTPException(403, "Not a member")` | `# path: fastapi-in-14-days/practice/day-09/01-workspaces-and-membership/reveal_bug.py` |
| The creator's owner membership is saved with the workspace | `[]` | `print(my_workspaces("ana"))` | `# path: fastapi-in-14-days/practice/day-09/01-workspaces-and-membership/owner_bug.py`<br>`owner = (workspace_id, user, "owner")`<br>`memberships.append(owner)`<br>`print(my_workspaces("ana"))  # ['Acme']` |

## Exercise

**is_member** (`exercise_1_is_member.py`)

- Given: members = {1: {'ana', 'bob'}}
- Task: write is_member(workspace_id, user), safe for a workspace that doesn't exist, and print it for (1, bob), (1, carol), and (2, ana)
- Expected: `True / False / False` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-09/01-workspaces-and-membership/exercise_1_is_member.py
members = {1: {"ana", "bob"}}

def is_member(
    workspace_id: int, user: str
) -> bool:
    """Is the user in that workspace?"""
    people = members.get(workspace_id, set())
    return user in people

print(is_member(1, "bob"))
print(is_member(1, "carol"))
print(is_member(2, "ana"))
```

</details>

## Recap

1. **Why does Bob get four oh four and not four oh three for Ana's workspace?**
   So he can't learn that it exists.
2. **Where is rule six enforced, and in how many places?**
   In create workspace, in one place: the owner membership is added in the same commit.
3. **Why is the membership check a dependency, and not code at the top of every route?**
   It's written once, and every route that needs it just asks for member dep. No route can forget it.

## Try it

In slash docs, authorize as Ana, create a workspace, then authorize as Bob and try to read it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
