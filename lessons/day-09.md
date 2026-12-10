# Day 9: Authorization with workspaces and roles

**Today's working output:** users only reach the workspaces they belong to, roles control what they can do inside them, and every project and task is scoped to a workspace.
**Time:** about 2 hours. **Commands run in WSL, inside `~/projects/workbase-api`, with the virtual environment active (`source .venv/bin/activate`).**

Day 8 answered *who are you?* (authentication). Today answers *what may you do?* (authorization). This is where an API stops being a demo and becomes safe to share.

## The rules we are going to enforce

1. Every endpoint except `/health`, `/auth/register` and `/auth/login` requires a valid token. *(Done on Day 8.)*
2. A user sees and touches only workspaces they are a member of. Someone else's workspace answers **404**, not 403, so its existence is not revealed.
3. Any member can create and edit projects and tasks in their workspace.
4. Only an **owner** can add or remove members, and only an owner can delete a project.
5. A task can only be assigned to a member of the same workspace.
6. A workspace's creator becomes its first owner automatically.
7. The last owner of a workspace cannot be removed.

Roles are `owner` and `member`, stored on the membership.

## Changes to the API

Projects now always belong to a workspace, so some Day 2 routes disappear: `GET /projects`, `POST /projects` and `PUT /projects/{id}`. Their replacements live under the workspace:

| Endpoint | Who |
| --- | --- |
| `POST /workspaces`, `GET /workspaces`, `GET /workspaces/{id}` | any logged-in user, for their own workspaces |
| `POST /workspaces/{id}/members`, `DELETE /workspaces/{id}/members/{user_id}` | owners |
| `POST /workspaces/{id}/projects`, `GET /workspaces/{id}/projects` | members |
| `GET /projects/{id}`, `PATCH /projects/{id}` | members |
| `DELETE /projects/{id}` | owners |
| `POST /projects/{id}/tasks`, `GET /projects/{id}/tasks`, `GET`, `PATCH`, `DELETE /tasks/{id}` | members |

Run the server in one terminal and the Validate commands in a second terminal. Each Validate assumes an **empty database**. To get one, stop the server, run this, and start the server again:

```bash
rm -f workbase.db && alembic upgrade head
```

---

## Lecture 1: Workspaces, and a dependency that checks membership (about 15 min)

Almost every rule above needs the same question answered first: *is this user a member of this workspace?* We answer it once, in a dependency, and reuse it everywhere.

Create `app/schemas/workspace.py`:

<!-- file: app/schemas/workspace.py -->
```python
from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, field_validator


class Role(StrEnum):
    owner = "owner"
    member = "member"


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class MemberAdd(BaseModel):
    email: EmailStr
    role: Role = Role.member

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class MemberRead(BaseModel):
    user_id: int
    email: str
    full_name: str
    role: Role


class WorkspaceRead(BaseModel):
    id: int
    name: str
    role: Role  # the role of the user who is asking


class WorkspaceDetail(WorkspaceRead):
    members: list[MemberRead]
```

Replace `app/dependencies.py`. The new part is `get_membership`. It looks for the logged-in user's membership in the workspace named in the URL, and answers **404** if there is none:

<!-- file: app/dependencies.py -->
```python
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

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_membership(workspace_id: int, user: CurrentUser, db: DbSession) -> Membership:
    membership = db.scalars(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == user.id
        )
    ).first()
    if membership is None:
        # 404, not 403: do not reveal that someone else's workspace exists.
        raise HTTPException(status_code=404, detail="Workspace not found")
    return membership


MemberDep = Annotated[Membership, Depends(get_membership)]


def get_project_or_404(project_id: int, db: DbSession) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]
```

Create `app/routers/workspaces.py`. Creating a workspace makes the creator its first owner (rule 6), in the same save:

<!-- file: app/routers/workspaces.py -->
```python
from fastapi import APIRouter, status
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession, MemberDep
from app.models.membership import Membership
from app.models.workspace import Workspace
from app.schemas.workspace import (
    MemberRead,
    Role,
    WorkspaceCreate,
    WorkspaceDetail,
    WorkspaceRead,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _member_read(membership: Membership) -> MemberRead:
    user = membership.user
    return MemberRead(
        user_id=user.id, email=user.email, full_name=user.full_name, role=membership.role
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=WorkspaceRead)
def create_workspace(data: WorkspaceCreate, user: CurrentUser, db: DbSession):
    workspace = Workspace(name=data.name, created_by=user.id)
    workspace.memberships.append(Membership(user_id=user.id, role=Role.owner))
    db.add(workspace)
    db.commit()
    return {"id": workspace.id, "name": workspace.name, "role": Role.owner}


@router.get("", response_model=list[WorkspaceRead])
def list_workspaces(user: CurrentUser, db: DbSession):
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Workspace.id)
    ).all()
    return [{"id": w.id, "name": w.name, "role": role} for w, role in rows]


@router.get("/{workspace_id}", response_model=WorkspaceDetail)
def get_workspace(membership: MemberDep):
    workspace = membership.workspace
    members = sorted(workspace.memberships, key=lambda m: m.id)
    return {
        "id": workspace.id,
        "name": workspace.name,
        "role": membership.role,
        "members": [_member_read(m) for m in members],
    }
```

Replace `app/main.py` to include the new router:

<!-- file: app/main.py -->
```python
from fastapi import Depends, FastAPI

from app.core.config import settings
from app.dependencies import get_current_user
from app.routers import auth, projects, tasks, users, workspaces

app = FastAPI(title=settings.app_name, version=settings.app_version)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

To test with several users, create a small helper that you can reuse for the rest of the course. Create `scripts/dev-users.sh`:

<!-- file: scripts/dev-users.sh -->
```bash
# Usage: source scripts/dev-users.sh
# Registers ana, bob and carol (if they do not exist yet), logs them in, and sets $ANA, $BOB and $CAROL.
# On an empty database they get ids 1, 2 and 3.
BASE=${BASE:-http://127.0.0.1:8000}

for who in ana bob carol; do
  curl -s -o /dev/null -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
    -d "{\"email\": \"$who@example.com\", \"full_name\": \"$who\", \"password\": \"s3cret-pass\"}"
done

login() {
  curl -s -X POST "$BASE/auth/login" -d "username=$1@example.com&password=s3cret-pass" \
    | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])'
}
ANA=$(login ana)
BOB=$(login bob)
CAROL=$(login carol)

# Usage: call <token> <METHOD> <path> [json-body]
# Prints the response body, then the HTTP status code on its own line.
call() {
  local token=$1 method=$2 path=$3 body=${4:-}
  if [ -n "$body" ]; then
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" \
      -H "Authorization: Bearer $token" -H "Content-Type: application/json" -d "$body"
  else
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" -H "Authorization: Bearer $token"
  fi
}
```

**Validate** (empty database, server running)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}'
call $ANA GET /workspaces
call $BOB GET /workspaces
call $BOB GET /workspaces/1
call $ANA GET /workspaces/1
```
Expected, in order:
- `{"id":1,"name":"Acme","role":"owner"}` then `201`: Ana created it and became the owner
- `[{"id":1,"name":"Acme","role":"owner"}]` then `200`
- `[]` then `200`: Bob sees nothing
- `{"detail":"Workspace not found"}` then `404`: Bob is told it does not exist
- `{"id":1,"name":"Acme","role":"owner","members":[{"user_id":1,"email":"ana@example.com","full_name":"ana","role":"owner"}]}` then `200`

**Recap**
1. Why does Bob get 404 and not 403 for Ana's workspace?
2. Where is rule 6 (the creator becomes an owner) enforced, and in how many places?
3. Why is the membership check a dependency and not code at the top of every route?

**Try it:** in `/docs`, click Authorize as Ana, create a workspace, then Authorize as Bob and try to read it.

---

## Lecture 2: Members, roles and the last owner (about 15 min)

Owners can add and remove members. We need a second dependency: it asks for the membership first, and then checks the role. It answers **403** (forbidden), because the user is a member and knows the workspace exists; they just lack the permission.

Add to `app/dependencies.py`: replace it with this version, which adds `require_owner`:

<!-- file: app/dependencies.py -->
```python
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

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_membership(workspace_id: int, user: CurrentUser, db: DbSession) -> Membership:
    membership = db.scalars(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == user.id
        )
    ).first()
    if membership is None:
        # 404, not 403: do not reveal that someone else's workspace exists.
        raise HTTPException(status_code=404, detail="Workspace not found")
    return membership


MemberDep = Annotated[Membership, Depends(get_membership)]


def require_owner(membership: MemberDep) -> Membership:
    if membership.role != Role.owner:
        raise HTTPException(status_code=403, detail="Only workspace owners can do this")
    return membership


OwnerDep = Annotated[Membership, Depends(require_owner)]


def get_project_or_404(project_id: int, db: DbSession) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]
```

Replace `app/routers/workspaces.py` with two new routes. Adding a member is owner-only. Removing a member is owner-only too, and it must never leave a workspace without an owner (rule 7):

<!-- file: app/routers/workspaces.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.dependencies import CurrentUser, DbSession, MemberDep, OwnerDep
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

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _member_read(membership: Membership) -> MemberRead:
    user = membership.user
    return MemberRead(
        user_id=user.id, email=user.email, full_name=user.full_name, role=membership.role
    )


def _owner_count(db: DbSession, workspace_id: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Membership)
        .where(Membership.workspace_id == workspace_id, Membership.role == Role.owner)
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=WorkspaceRead)
def create_workspace(data: WorkspaceCreate, user: CurrentUser, db: DbSession):
    workspace = Workspace(name=data.name, created_by=user.id)
    workspace.memberships.append(Membership(user_id=user.id, role=Role.owner))
    db.add(workspace)
    db.commit()
    return {"id": workspace.id, "name": workspace.name, "role": Role.owner}


@router.get("", response_model=list[WorkspaceRead])
def list_workspaces(user: CurrentUser, db: DbSession):
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Workspace.id)
    ).all()
    return [{"id": w.id, "name": w.name, "role": role} for w, role in rows]


@router.get("/{workspace_id}", response_model=WorkspaceDetail)
def get_workspace(membership: MemberDep):
    workspace = membership.workspace
    members = sorted(workspace.memberships, key=lambda m: m.id)
    return {
        "id": workspace.id,
        "name": workspace.name,
        "role": membership.role,
        "members": [_member_read(m) for m in members],
    }


@router.post(
    "/{workspace_id}/members", status_code=status.HTTP_201_CREATED, response_model=MemberRead
)
def add_member(data: MemberAdd, owner: OwnerDep, db: DbSession):
    user = db.scalars(select(User).where(User.email == data.email)).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    membership = Membership(user_id=user.id, workspace_id=owner.workspace_id, role=data.role)
    db.add(membership)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="User is already a member") from None
    return _member_read(membership)


@router.delete("/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(user_id: int, owner: OwnerDep, db: DbSession) -> None:
    membership = db.scalars(
        select(Membership).where(
            Membership.workspace_id == owner.workspace_id, Membership.user_id == user_id
        )
    ).first()
    if membership is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if membership.role == Role.owner and _owner_count(db, owner.workspace_id) == 1:
        raise HTTPException(status_code=409, detail="A workspace needs at least one owner")
    db.delete(membership)
    db.commit()
```

**Validate** (empty database)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}'
call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}'
call $BOB POST /workspaces/1/members '{"email": "carol@example.com"}'
call $ANA POST /workspaces/1/members '{"email": "nobody@example.com"}'
call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}'
call $ANA DELETE /workspaces/1/members/1
call $ANA DELETE /workspaces/1/members/2
call $BOB GET /workspaces/1
```
Expected, in order (the first call is Ana creating the workspace):
- `{"id":1,"name":"Acme","role":"owner"}` then `201`
- `{"user_id":2,"email":"bob@example.com","full_name":"bob","role":"member"}` then `201`
- `{"detail":"Only workspace owners can do this"}` then `403`: Bob is a member, but not an owner
- `{"detail":"User not found"}` then `404`
- `{"detail":"User is already a member"}` then `409`
- `{"detail":"A workspace needs at least one owner"}` then `409`: Ana is the only owner
- an empty line, then `204`: Ana removed Bob
- `{"detail":"Workspace not found"}` then `404`: Bob is no longer a member

**Recap**
1. Why does Bob get 403 here, but Carol would get 404 on the same URL?
2. Why do we count owners before deleting a membership?
3. Which status code do we return when someone adds a member twice, and why?

**Try it:** add Bob with `{"email": "bob@example.com", "role": "owner"}`. Then Ana can remove herself.

---

## Lecture 3: A workspace on every project: the migration (about 15 min)

Since Day 5, a project's `workspace_id` has been optional. From today every project must belong to a workspace, so the column becomes required. That is a change to an existing table, which means a migration.

Replace `app/models/project.py`. The only changes are `workspace_id` and `workspace`, which are no longer optional:

<!-- file: app/models/project.py -->
```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"))
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), default=None)
    status: Mapped[str] = mapped_column(String(20), default="active")
    internal_note: Mapped[str] = mapped_column(String(200), default="created via api")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    workspace: Mapped["Workspace"] = relationship(back_populates="projects")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
```

Generate the migration. First, put the database at the state Day 8 left it:

```bash
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m "require a workspace on every project"
```

Open the new file in `alembic/versions/`. Alembic noticed the column became `nullable=False`. **But there is a catch:** projects created on earlier days have no workspace, so the database would refuse the change. A migration can also change data. Add these two lines right under `def upgrade() -> None:` (and its docstring, if there is one), before the existing commands. Tasks go first, because they point at projects:

```python
    op.execute("DELETE FROM tasks WHERE project_id IN (SELECT id FROM projects WHERE workspace_id IS NULL)")
    op.execute("DELETE FROM projects WHERE workspace_id IS NULL")
```

Then apply it:

```bash
alembic upgrade head
```

**Validate**
```bash
python -c "from sqlalchemy import inspect; from app.core.database import engine; print([c['nullable'] for c in inspect(engine).get_columns('projects') if c['name'] == 'workspace_id'])"
```
Expected: `[False]`.

**Recap**
1. Why must the migration delete the old projects instead of leaving them?
2. Why are the tasks deleted before the projects?
3. What would `alembic upgrade head` have done without those two lines, on a database with an old project in it?

**Try it:** run `alembic downgrade -1`, run the validate command again (you should see `[True]`), then `alembic upgrade head`.

---

## Lecture 4: Scoping projects and tasks to a workspace (about 15 min)

Now rules 2 to 5 reach the projects and tasks. The principle is **scoping**: every lookup includes the logged-in user's membership, so a record the user may not see is simply not found. That is why the outsider gets a 404.

Replace `app/dependencies.py`. Three dependencies change: `get_project_or_404` and `get_task_or_404` only find records in workspaces the user belongs to, and `require_project_owner` guards deleting a project:

<!-- file: app/dependencies.py -->
```python
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.membership import Membership
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.workspace import Role

DbSession = Annotated[Session, Depends(get_db)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def _membership(db: Session, user_id: int, workspace_id: int) -> Membership | None:
    return db.scalars(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == user_id
        )
    ).first()


def get_membership(workspace_id: int, user: CurrentUser, db: DbSession) -> Membership:
    membership = _membership(db, user.id, workspace_id)
    if membership is None:
        # 404, not 403: do not reveal that someone else's workspace exists.
        raise HTTPException(status_code=404, detail="Workspace not found")
    return membership


MemberDep = Annotated[Membership, Depends(get_membership)]


def require_owner(membership: MemberDep) -> Membership:
    if membership.role != Role.owner:
        raise HTTPException(status_code=403, detail="Only workspace owners can do this")
    return membership


OwnerDep = Annotated[Membership, Depends(require_owner)]


def get_project_or_404(project_id: int, user: CurrentUser, db: DbSession) -> Project:
    project = db.scalars(
        select(Project)
        .join(Membership, Membership.workspace_id == Project.workspace_id)
        .where(Project.id == project_id, Membership.user_id == user.id)
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]


def require_project_owner(project: ProjectDep, user: CurrentUser, db: DbSession) -> Project:
    membership = _membership(db, user.id, project.workspace_id)
    if membership is None or membership.role != Role.owner:
        raise HTTPException(status_code=403, detail="Only workspace owners can do this")
    return project


OwnerProjectDep = Annotated[Project, Depends(require_project_owner)]


def get_task_or_404(task_id: int, user: CurrentUser, db: DbSession) -> Task:
    task = db.scalars(
        select(Task)
        .join(Project, Project.id == Task.project_id)
        .join(Membership, Membership.workspace_id == Project.workspace_id)
        .where(Task.id == task_id, Membership.user_id == user.id)
    ).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


TaskDep = Annotated[Task, Depends(get_task_or_404)]
```

Replace `app/routers/projects.py`. Projects are created and listed under their workspace, and the old global routes are gone:

<!-- file: app/routers/projects.py -->
```python
from typing import Annotated

from fastapi import APIRouter, Query, status
from sqlalchemy import select

from app.dependencies import DbSession, MemberDep, OwnerProjectDep, ProjectDep
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate

router = APIRouter(tags=["projects"])


@router.post(
    "/workspaces/{workspace_id}/projects",
    status_code=status.HTTP_201_CREATED,
    response_model=ProjectRead,
)
def create_project(data: ProjectCreate, membership: MemberDep, db: DbSession):
    project = Project(workspace_id=membership.workspace_id, **data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/workspaces/{workspace_id}/projects", response_model=list[ProjectRead])
def list_projects(
    membership: MemberDep, db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 10
):
    query = select(Project).where(Project.workspace_id == membership.workspace_id)
    return db.scalars(query.order_by(Project.id).limit(limit)).all()


@router.get("/projects/{project_id}", response_model=ProjectDetail)
def get_project(project: ProjectDep):
    return ProjectDetail.model_validate(project)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
def update_project(data: ProjectUpdate, project: ProjectDep, db: DbSession):
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project: OwnerProjectDep, db: DbSession) -> None:
    db.delete(project)
    db.commit()
```

Replace `app/routers/tasks.py`. Task routes now use `TaskDep`, and the assignee rule (rule 5) is stricter: the user must be a member of the project's workspace.

<!-- file: app/routers/tasks.py -->
```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import DbSession, ProjectDep, TaskDep
from app.models.membership import Membership
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(tags=["tasks"])


def _check_assignee(db: Session, workspace_id: int, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    is_member = db.scalars(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == assignee_id
        )
    ).first()
    if is_member is None:
        raise HTTPException(status_code=422, detail="Assignee must be a member of the workspace")


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)
def create_task(data: TaskCreate, project: ProjectDep, db: DbSession):
    _check_assignee(db, project.workspace_id, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def list_tasks(project: ProjectDep, db: DbSession):
    return db.scalars(select(Task).where(Task.project_id == project.id).order_by(Task.id)).all()


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task: TaskDep):
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(data: TaskUpdate, task: TaskDep, db: DbSession):
    _check_assignee(db, task.project.workspace_id, data.assignee_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task: TaskDep, db: DbSession) -> None:
    db.delete(task)
    db.commit()
```

**Validate** (empty database)
```bash
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}' > /dev/null
call $BOB POST /workspaces/1/projects '{"name": "Alpha"}'
call $BOB PATCH /projects/1 '{"description": "By Bob"}'
call $BOB DELETE /projects/1
call $CAROL GET /projects/1
call $CAROL POST /workspaces/1/projects '{"name": "Intruder"}'
call $ANA POST /projects/1/tasks '{"title": "One"}' > /dev/null
call $ANA PATCH /tasks/1 '{"assignee_id": 3}'
call $ANA PATCH /tasks/1 '{"assignee_id": 2}'
call $CAROL GET /tasks/1
call $ANA DELETE /projects/1
```
Expected, in order:
- `{"id":1,"name":"Alpha","description":null,"status":"active"}` then `201`: a member can create projects (rule 3)
- `{"id":1,"name":"Alpha","description":"By Bob","status":"active"}` then `200`: and edit them
- `{"detail":"Only workspace owners can do this"}` then `403`: but only an owner can delete (rule 4)
- `{"detail":"Project not found"}` then `404`: Carol is an outsider
- `{"detail":"Workspace not found"}` then `404`
- `{"detail":"Assignee must be a member of the workspace"}` then `422`: Carol is not a member (rule 5)
- `{"id":1,"project_id":1,"title":"One","description":null,"status":"todo","priority":"medium","assignee_id":2,"due_date":null}` then `200`: Bob is
- `{"detail":"Task not found"}` then `404`
- an empty line, then `204`: Ana, an owner, deleted the project

**Recap**
1. How does the query in `get_project_or_404` make the 404 for outsiders automatic?
2. Why does deleting a project answer 403 for Bob but 404 for Carol?
3. Which dependency would you change if members of two workspaces should be able to share a project?

**Try it:** in `/docs`, log in as Bob and try every project endpoint on Ana's project.

---

## Lecture 5: Tests for who may do what (about 20 min)

Authorization bugs are silent: everything seems to work for the right user, and nobody notices that the wrong user can also do it. The only defence is tests with **two users**.

Replace `tests/conftest.py`. The new fixture `make_client` creates a user and returns a client logged in as them, so a test can have as many users as it needs. `auth_client` is the first user, and `workspace_id` is a workspace they own:

<!-- file: tests/conftest.py -->
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    session = sessionmaker(bind=engine, autoflush=False)()
    yield session
    session.close()


@pytest.fixture
def client(engine):
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_client(client, db):
    """Returns a function that creates a user and a client logged in as that user."""

    def _make(email, full_name="Test User"):
        user = User(email=email, full_name=full_name, hashed_password="not-used")
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def auth_client(make_client):
    return make_client("tester@example.com", "Tester")


@pytest.fixture
def workspace_id(auth_client):
    return auth_client.post("/workspaces", json={"name": "Acme"}).json()["id"]
```

Replace `tests/test_login.py`. Two assertions change, because `GET /projects` no longer exists:

<!-- file: tests/test_login.py -->
```python
REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}
LOGIN = {"username": "ana@example.com", "password": "s3cret-pass"}


def _token(client):
    client.post("/auth/register", json=REGISTRATION)
    return client.post("/auth/login", data=LOGIN).json()["access_token"]


def test_login_returns_a_bearer_token(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data=LOGIN)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_wrong_password_is_rejected(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data={**LOGIN, "password": "wrong-pass"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_unknown_email_gets_the_same_answer(client):
    response = client.post("/auth/login", data={**LOGIN, "username": "nobody@example.com"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_token_opens_the_me_endpoint(client):
    token = _token(client)
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_protected_routes_require_a_token(client):
    assert client.get("/workspaces").status_code == 401
    assert client.post("/workspaces", json={"name": "Acme"}).status_code == 401
    assert client.get("/projects/1").status_code == 401
    assert client.get("/tasks/1").status_code == 401
    assert client.get("/users/me").status_code == 401


def test_public_routes_stay_public(client):
    assert client.get("/health").status_code == 200
    assert client.post("/auth/register", json=REGISTRATION).status_code == 201


def test_patch_me_updates_only_the_name(auth_client):
    response = auth_client.patch("/users/me", json={"full_name": "New Name"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "New Name"
    assert response.json()["email"] == "tester@example.com"
```

Replace `tests/test_projects.py`. The same tests as before, now inside a workspace, plus one new one:

<!-- file: tests/test_projects.py -->
```python
def _projects_url(workspace_id):
    return f"/workspaces/{workspace_id}/projects"


def test_create_project(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }


def test_response_hides_internal_fields(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    assert "internal_note" not in response.json()


def test_short_name_is_rejected(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "ab"})
    assert response.status_code == 422


def test_missing_project_returns_404(auth_client):
    assert auth_client.get("/projects/999").status_code == 404


def test_null_name_is_rejected_on_patch(auth_client, workspace_id):
    project_id = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"}).json()["id"]
    response = auth_client.patch(f"/projects/{project_id}", json={"name": None})
    assert response.status_code == 422


def test_list_projects_of_a_workspace(auth_client, workspace_id):
    auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    auth_client.post(_projects_url(workspace_id), json={"name": "Bravo"})
    response = auth_client.get(_projects_url(workspace_id))
    assert [project["name"] for project in response.json()] == ["Alpha", "Bravo"]
```

Replace `tests/test_tasks.py`. These are the Day 6 tests inside a workspace. Two change meaning: the assignee must be a member, not just any user.

<!-- file: tests/test_tasks.py -->
```python
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.task import Task


def _make_project(client, workspace_id, name="Alpha"):
    return client.post(f"/workspaces/{workspace_id}/projects", json={"name": name}).json()["id"]


def _make_task(client, workspace_id, title="Write spec"):
    project_id = _make_project(client, workspace_id)
    return client.post(f"/projects/{project_id}/tasks", json={"title": title}).json()["id"]


def test_created_task_appears_nested_in_project(auth_client, workspace_id):
    project_id = _make_project(auth_client, workspace_id)
    response = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert response.status_code == 201
    project = auth_client.get(f"/projects/{project_id}").json()
    assert [task["title"] for task in project["tasks"]] == ["Write spec"]


def test_task_for_missing_project_returns_404(auth_client):
    response = auth_client.post("/projects/999/tasks", json={"title": "Orphan"})
    assert response.status_code == 404


def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_a_project_deletes_its_tasks(auth_client, db, workspace_id):
    project_id = _make_project(auth_client, workspace_id)
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert auth_client.delete(f"/projects/{project_id}").status_code == 204
    assert db.scalars(select(Task)).all() == []


def test_list_tasks_for_a_project(auth_client, workspace_id):
    project_id = _make_project(auth_client, workspace_id)
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"})
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Two"})
    response = auth_client.get(f"/projects/{project_id}/tasks")
    assert [task["title"] for task in response.json()] == ["One", "Two"]


def test_update_changes_only_the_sent_fields(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["title"] == "Write spec"


def test_invalid_status_is_rejected(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.patch(f"/tasks/{task_id}", json={"status": "finished"})
    assert response.status_code == 422


def test_null_title_is_rejected(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.patch(f"/tasks/{task_id}", json={"title": None})
    assert response.status_code == 422


def test_unknown_assignee_is_rejected(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": 999})
    assert response.status_code == 422
    assert response.json()["detail"] == "Assignee must be a member of the workspace"


def test_a_member_can_be_assigned(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": bob_id})
    assert response.status_code == 200
    assert response.json()["assignee_id"] == bob_id


def test_missing_task_returns_404(auth_client):
    assert auth_client.get("/tasks/999").status_code == 404


def test_delete_task(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    assert auth_client.delete(f"/tasks/{task_id}").status_code == 204
    assert auth_client.get(f"/tasks/{task_id}").status_code == 404
```

Create `tests/test_workspaces.py`. These tests prove rules 2, 4, 6 and 7:

<!-- file: tests/test_workspaces.py -->
```python
def _me(client):
    return client.get("/users/me").json()["id"]


def test_creator_becomes_the_first_owner(auth_client):
    response = auth_client.post("/workspaces", json={"name": "Acme"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "Acme", "role": "owner"}
    members = auth_client.get("/workspaces/1").json()["members"]
    assert [(m["user_id"], m["role"]) for m in members] == [(_me(auth_client), "owner")]


def test_list_shows_only_my_workspaces(auth_client, make_client):
    auth_client.post("/workspaces", json={"name": "Acme"})
    bob = make_client("bob@example.com", "Bob")
    assert bob.get("/workspaces").json() == []
    assert len(auth_client.get("/workspaces").json()) == 1


def test_someone_elses_workspace_is_a_404(make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 404


def test_owner_can_add_a_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    response = auth_client.post(url, json={"email": "bob@example.com"})
    assert response.status_code == 201
    assert response.json()["role"] == "member"
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 200


def test_member_cannot_add_members(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    make_client("carol@example.com", "Carol")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(url, json={"email": "bob@example.com"})
    response = bob.post(url, json={"email": "carol@example.com"})
    assert response.status_code == 403


def test_unknown_user_cannot_be_added(auth_client, workspace_id):
    url = f"/workspaces/{workspace_id}/members"
    assert auth_client.post(url, json={"email": "nobody@example.com"}).status_code == 404


def test_adding_the_same_member_twice_is_a_conflict(auth_client, make_client, workspace_id):
    make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    assert auth_client.post(url, json={"email": "bob@example.com"}).status_code == 201
    assert auth_client.post(url, json={"email": "bob@example.com"}).status_code == 409


def test_last_owner_cannot_be_removed(auth_client, workspace_id):
    url = f"/workspaces/{workspace_id}/members/{_me(auth_client)}"
    response = auth_client.delete(url)
    assert response.status_code == 409
    assert response.json()["detail"] == "A workspace needs at least one owner"


def test_owner_can_remove_a_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/{_me(bob)}")
    assert response.status_code == 204
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 404


def test_outsider_cannot_create_projects_in_the_workspace(make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    response = bob.post(f"/workspaces/{workspace_id}/projects", json={"name": "Intruder"})
    assert response.status_code == 404
```

Create `tests/test_permissions.py`. These tests prove rules 3, 4 and 5 on projects and tasks:

<!-- file: tests/test_permissions.py -->
```python
def _me(client):
    return client.get("/users/me").json()["id"]


def _add_member(owner, workspace_id, email):
    return owner.post(f"/workspaces/{workspace_id}/members", json={"email": email})


def _make_project(client, workspace_id):
    return client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"}).json()["id"]


def test_member_can_create_and_edit_projects_and_tasks(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add_member(auth_client, workspace_id, "bob@example.com")
    response = bob.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    assert response.status_code == 201
    project_id = response.json()["id"]
    assert bob.patch(f"/projects/{project_id}", json={"description": "By Bob"}).status_code == 200
    assert bob.post(f"/projects/{project_id}/tasks", json={"title": "One"}).status_code == 201


def test_member_cannot_delete_a_project(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add_member(auth_client, workspace_id, "bob@example.com")
    project_id = _make_project(auth_client, workspace_id)
    assert bob.delete(f"/projects/{project_id}").status_code == 403
    assert auth_client.delete(f"/projects/{project_id}").status_code == 204


def test_outsider_cannot_see_projects_or_tasks(auth_client, make_client, workspace_id):
    project_id = _make_project(auth_client, workspace_id)
    task_id = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]
    carol = make_client("carol@example.com", "Carol")
    for url in (f"/projects/{project_id}", f"/projects/{project_id}/tasks", f"/tasks/{task_id}"):
        assert carol.get(url).status_code == 404


def test_assignee_must_be_a_workspace_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    project_id = _make_project(auth_client, workspace_id)
    task_id = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]
    assert auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": _me(bob)}).status_code == 422
    _add_member(auth_client, workspace_id, "bob@example.com")
    assert auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": _me(bob)}).status_code == 200
```

**Validate**
```bash
python -m pytest -q
```
Expected: a final line starting with `44 passed`.

**Recap**
1. Which test fails if someone removes the membership check from `get_project_or_404`?
2. Why do these tests need two users, when the Day 3 tests needed none?
3. What do the tests say about 403 versus 404?

**Try it:** in `get_membership`, change the 404 to a 403, run the tests, and see how many tests notice. Then undo.

---

## Daily exercise

Add `PATCH /workspaces/{workspace_id}` to rename a workspace. Only owners may do it, so use `OwnerDep`. You need a `WorkspaceUpdate` schema with a `name` that rejects an explicit `null` (see `TaskUpdate`), and a test proving a member gets 403.

## Daily challenge

Write a test proving that user B, who is not a member, can neither update nor delete user A's task: both return 404. Then run the tests.

## Done when

- All seven rules above are enforced, for workspaces, projects and tasks
- A test with two users proves that user B cannot read user A's workspace
- `alembic upgrade head` builds the database from empty, and `python -m pytest` passes
- Your work is committed. Run `scripts/student-finish-day.sh 9`.
