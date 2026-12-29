# Day 9, Lecture 2: Members, roles and the last owner

*FastAPI in 14 Days · Day 9 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Let owners add and remove members, and never remove the last owner.

## Key ideas

- `require_owner` builds on the membership check: 404 for outsiders, then 403 for members.
- Compare with the enum member, `Role.owner`, not a hand-typed string.
- The last owner is when the owner count is one, counted before removing.
- Adding someone twice is a 409; adding an email nobody registered is a 404.
- `OwnerDep` is the owner-only version of `MemberDep`.

## Commands

```bash
mkdir -p practice/day-09/02-members-roles-and-the-last-owner
python practice/day-09/02-members-roles-and-the-last-owner/example_d09_l02_01.py
python practice/day-09/02-members-roles-and-the-last-owner/last_owner_bug.py
python practice/day-09/02-members-roles-and-the-last-owner/role_bug.py
python practice/day-09/02-members-roles-and-the-last-owner/exercise_1_can_remove.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/02-members-roles-and-the-last-owner/acme.json
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/bob.json
source scripts/dev-users.sh && call $BOB POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/carol.json
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/nobody.json
source scripts/dev-users.sh && call $ANA DELETE /workspaces/1/members/1
source scripts/dev-users.sh && call $ANA DELETE /workspaces/1/members/2
source scripts/dev-users.sh && call $BOB GET /workspaces/1
```

## Examples

### `example_d09_l02_01.py`: a role check that builds on the membership check: 404, then 403

```python
# path: fastapi-in-14-days/practice/day-09/02-members-roles-and-the-last-owner/example_d09_l02_01.py
from typing import Annotated
from fastapi import Depends, FastAPI, Header
from fastapi import HTTPException
from fastapi.testclient import TestClient

roles = {1: {"ana": "owner", "bob": "member"}}
NOT_FOUND = "Workspace not found"
OWNERS_ONLY = "Only workspace owners can do this"
User = Annotated[str, Header()]

def get_membership(
    workspace_id: int, user: User
) -> str:
    """The user's role, or a 404."""
    role = roles.get(workspace_id, {}).get(user)

    if role is None:
        raise HTTPException(404, NOT_FOUND)
    return role

Member = Annotated[str, Depends(get_membership)]

def require_owner(role: Member) -> str:
    """The role, if it's owner; else a 403."""

    if role != "owner":
        raise HTTPException(403, OWNERS_ONLY)
    return role

app = FastAPI()
Owner = Annotated[str, Depends(require_owner)]
PATH = "/workspaces/{workspace_id}"

@app.delete(PATH + "/members/{user_id}")
def remove(role: Owner) -> dict:
    """Say the member was removed."""
    return {"removed": True}

client = TestClient(app)

for user in ["ana", "bob", "carol"]:
    url = "/workspaces/1/members/2"
    headers = {"user": user}
    answer = client.delete(url, headers=headers)
    print(answer.status_code)
```

Output:

```text
200
403
404
```

Two hundred, four oh three, four oh four. Bob is a member, so he hears forbidden. Carol isn't, so she still hears not found: the membership check runs first.

## Workbase: what this lecture adds

### `acme.json`: a workspace called Acme

```json
{"name": "Acme"}
```

### `bob.json`: add Bob

```json
{"email": "bob@example.com"}
```

### `carol.json`: add Carol

```json
{"email": "carol@example.com"}
```

### `nobody.json`: add someone who isn't registered

```json
{"email": "nobody@example.com"}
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
from app.schemas.workspace import Role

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

def require_owner(
    membership: MemberDep,
) -> Membership:
    """The owner's membership, or a 403."""

    if membership.role != Role.owner:
        raise HTTPException(
            status_code=403,
            detail=(
                "Only workspace owners can do"
                " this"
            ),
        )
    return membership
OwnerDep = Annotated[
    Membership, Depends(require_owner)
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
from fastapi import (
    APIRouter,
    HTTPException,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from app.dependencies import (
    CurrentUser,
    DbSession,
    MemberDep,
    OwnerDep,
)
from app.models.membership import Membership
from app.models.user import User
from app.models.workspace import Workspace
from app.schemas.workspace import (
    MemberAdd,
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

def _owner_count(
    db: DbSession, workspace_id: int
) -> int:
    """How many owners the workspace has."""
    return db.scalar(
        select(func.count())
        .select_from(Membership)
        .where(
            Membership.workspace_id
            == workspace_id,
            Membership.role == Role.owner,
        )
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

@router.post(
    "/{workspace_id}/members",
    status_code=status.HTTP_201_CREATED,
    response_model=MemberRead,
)

def add_member(
    data: MemberAdd,
    owner: OwnerDep,
    db: DbSession,
):
    """Add a user to the workspace by email."""
    user = db.scalars(
        select(User).where(
            User.email == data.email
        )
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    membership = Membership(
        user_id=user.id,
        workspace_id=owner.workspace_id,
        role=data.role,
    )
    db.add(membership)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="User is already a member",
        ) from None
    return _member_read(membership)

@router.delete(
    "/{workspace_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def remove_member(
    user_id: int, owner: OwnerDep, db: DbSession
) -> None:
    """Remove a member, keeping one owner."""
    membership = db.scalars(
        select(Membership).where(
            Membership.workspace_id
            == owner.workspace_id,
            Membership.user_id == user_id,
        )
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=404,
            detail="Member not found",
        )

    if (
        membership.role == Role.owner
        and _owner_count(db, owner.workspace_id)
        == 1
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "A workspace needs at least one"
                " owner"
            ),
        )
    db.delete(membership)
    db.commit()
```

## Validate

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/02-members-roles-and-the-last-owner/acme.json
```

Expected:

```text
{"id":1,"name":"Acme","role":"owner"}
201
```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/bob.json
```

Expected:

```text
{"user_id":2,"email":"bob@example.com","full_name":"bob","role":"member"}
201
```

```bash
source scripts/dev-users.sh && call $BOB POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/carol.json
```

Expected:

```text
{"detail":"Only workspace owners can do this"}
403
```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/nobody.json
```

Expected:

```text
{"detail":"User not found"}
404
```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/02-members-roles-and-the-last-owner/bob.json
```

Expected:

```text
{"detail":"User is already a member"}
409
```

```bash
source scripts/dev-users.sh && call $ANA DELETE /workspaces/1/members/1
```

Expected:

```text
{"detail":"A workspace needs at least one owner"}
409
```

```bash
source scripts/dev-users.sh && call $ANA DELETE /workspaces/1/members/2
```

Expected:

```text
204
```

```bash
source scripts/dev-users.sh && call $BOB GET /workspaces/1
```

Expected:

```text
{"detail":"Workspace not found"}
404
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The last owner is when the count is one, before removing | `204` | `if user in owners and len(owners) == 0:` | `# path: fastapi-in-14-days/practice/day-09/02-members-roles-and-the-last-owner/last_owner_bug.py`<br>`if user in owners and len(owners) == 1:` |
| Compare with the enum member, not a hand-typed string | `False` | `return role == "Owner"` | `# path: fastapi-in-14-days/practice/day-09/02-members-roles-and-the-last-owner/role_bug.py`<br>`return role == Role.owner` |

## Exercise

**The last owner** (`exercise_1_can_remove.py`)

- Given: memberships = [(1, 'ana', 'owner'), (1, 'bob', 'member'), (2, 'carol', 'owner')]
- Task: write owner_count and can_remove, which refuses the last owner, and print can_remove for (1, ana) and (1, bob)
- Expected: `False / True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-09/02-members-roles-and-the-last-owner/exercise_1_can_remove.py
memberships = [(1, "ana", "owner")]
memberships += [(1, "bob", "member")]
memberships += [(2, "carol", "owner")]

def owner_count(workspace_id: int) -> int:
    """How many owners the workspace has."""
    return sum(
        1

        for w, u, role in memberships

        if w == workspace_id and role == "owner"
    )

def can_remove(
    workspace_id: int, user: str
) -> bool:
    """May this user leave the workspace?"""
    role = next(
        r

        for w, u, r in memberships

        if w == workspace_id and u == user
    )
    last = owner_count(workspace_id) == 1
    return not (role == "owner" and last)

print(can_remove(1, "ana"))
print(can_remove(1, "bob"))
```

</details>

## Recap

1. **Why does Bob get four oh three here, but Carol would get four oh four on the same URL?**
   Bob is a member, so he knows the workspace exists. Carol isn't, so she's told it doesn't.
2. **Why do we count owners before deleting a membership?**
   To refuse removing the last one. After the delete it would be too late.
3. **Which status code do we return when someone adds a member twice, and why?**
   Four oh nine, conflict: the request is valid, but clashes with a membership that already exists.

## Try it

Add Bob with the role owner. Then Ana can remove herself.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
