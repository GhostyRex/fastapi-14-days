# Day 9, Lecture 4: Scoping projects and tasks to a workspace

*FastAPI in 14 Days · Day 9 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Scope every project and task lookup to the user's workspaces, so outsiders find nothing.

## Key ideas

- A scoped lookup joins through the membership: for an outsider the join finds nothing, so it's a 404.
- Every lookup includes the user's membership, never just the id.
- Members can create and edit; only owners delete projects.
- An assignee must be a member of the workspace, not just a registered user.
- Bob, a member, can edit a project but gets 403 deleting it; Carol, an outsider, gets 404.

## Commands

```bash
mkdir -p practice/day-09/04-scoping-projects-and-tasks
python practice/day-09/04-scoping-projects-and-tasks/example_d09_l04_01.py
python practice/day-09/04-scoping-projects-and-tasks/scope_bug.py
python practice/day-09/04-scoping-projects-and-tasks/assignee_bug.py
python practice/day-09/04-scoping-projects-and-tasks/exercise_1_find_task.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/04-scoping-projects-and-tasks/acme.json > /dev/null
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/04-scoping-projects-and-tasks/bob.json > /dev/null
source scripts/dev-users.sh && call $BOB POST /workspaces/1/projects @practice/day-09/04-scoping-projects-and-tasks/alpha.json
source scripts/dev-users.sh && call $BOB PATCH /projects/1 @practice/day-09/04-scoping-projects-and-tasks/by-bob.json
source scripts/dev-users.sh && call $BOB DELETE /projects/1
source scripts/dev-users.sh && call $CAROL GET /projects/1
source scripts/dev-users.sh && call $CAROL POST /workspaces/1/projects @practice/day-09/04-scoping-projects-and-tasks/intruder.json
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-09/04-scoping-projects-and-tasks/one.json > /dev/null
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-09/04-scoping-projects-and-tasks/carol-assignee.json
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-09/04-scoping-projects-and-tasks/bob-assignee.json
source scripts/dev-users.sh && call $CAROL GET /tasks/1
source scripts/dev-users.sh && call $ANA DELETE /projects/1
```

## Examples

### `example_d09_l04_01.py`: a scoped lookup: the join finds nothing for an outsider

```python
# path: fastapi-in-14-days/practice/day-09/04-scoping-projects-and-tasks/example_d09_l04_01.py
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Project(Base):
    """A project, in one workspace."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    workspace_id: Mapped[int]

class Membership(Base):
    """A user's place in a workspace."""
    __tablename__ = "memberships"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    workspace_id: Mapped[int]
    user_id: Mapped[int]

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
session = Session(engine)
session.add(Project(workspace_id=1))
session.add(Membership(workspace_id=1, user_id=1))

def find(project_id: int, user_id: int):
    """The project, if the user is a member."""
    on = (
        Membership.workspace_id
        == Project.workspace_id
    )
    query = select(Project).join(Membership, on)
    query = query.where(
        Project.id == project_id,
        Membership.user_id == user_id,
    )
    return session.scalars(query).first()

print(find(1, 1) is not None, find(1, 3))
```

Output:

```text
True None
```

True, then None. For user three, the join has no membership row to match, so there's no project. No separate permission check is needed: the four oh four is automatic.

## Workbase: what this lecture adds

### `acme.json`: a workspace called Acme

```json
{"name": "Acme"}
```

### `bob.json`: add Bob

```json
{"email": "bob@example.com"}
```

### `alpha.json`: a project called Alpha

```json
{"name": "Alpha"}
```

### `by-bob.json`: a description

```json
{"description": "By Bob"}
```

### `intruder.json`: Carol's project

```json
{"name": "Intruder"}
```

### `one.json`: a task called One

```json
{"title": "One"}
```

### `carol-assignee.json`: assign Carol

```json
{"assignee_id": 3}
```

### `bob-assignee.json`: assign Bob

```json
{"assignee_id": 2}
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
from app.models.task import Task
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

def _membership(
    db: Session, user_id: int, workspace_id: int
) -> Membership | None:
    """The user's membership there, or None."""
    return db.scalars(
        select(Membership).where(
            Membership.workspace_id
            == workspace_id,
            Membership.user_id == user_id,
        )
    ).first()

def get_membership(
    workspace_id: int,
    user: CurrentUser,
    db: DbSession,
) -> Membership:
    """The user's membership, or a 404."""
    membership = _membership(
        db, user.id, workspace_id
    )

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
    project_id: int,
    user: CurrentUser,
    db: DbSession,
) -> Project:
    """The project in the path, or a 404."""
    project = db.scalars(
        select(Project)
        .join(
            Membership,
            Membership.workspace_id
            == Project.workspace_id,
        )
        .where(
            Project.id == project_id,
            Membership.user_id == user.id,
        )
    ).first()

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )
    return project
ProjectDep = Annotated[
    Project, Depends(get_project_or_404)
]

def require_project_owner(
    project: ProjectDep,
    user: CurrentUser,
    db: DbSession,
) -> Project:
    """The project, if the user is an owner."""
    membership = _membership(
        db, user.id, project.workspace_id
    )

    if (
        membership is None
        or membership.role != Role.owner
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Only workspace owners can do"
                " this"
            ),
        )
    return project
OwnerProjectDep = Annotated[
    Project, Depends(require_project_owner)
]

def get_task_or_404(
    task_id: int, user: CurrentUser, db: DbSession
) -> Task:
    """The user's task with this id, or a 404."""
    task = db.scalars(
        select(Task)
        .join(
            Project, Project.id == Task.project_id
        )
        .join(
            Membership,
            Membership.workspace_id
            == Project.workspace_id,
        )
        .where(
            Task.id == task_id,
            Membership.user_id == user.id,
        )
    ).first()

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )
    return task
TaskDep = Annotated[
    Task, Depends(get_task_or_404)
]
```

### `app/routers/projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/projects.py
from typing import Annotated
from fastapi import APIRouter, Query, status
from sqlalchemy import select
from app.dependencies import (
    DbSession,
    MemberDep,
    OwnerProjectDep,
    ProjectDep,
)
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectRead,
    ProjectUpdate,
)

router = APIRouter(tags=["projects"])
Limit = Annotated[int, Query(ge=1, le=100)]


@router.post(
    "/workspaces/{workspace_id}/projects",
    status_code=status.HTTP_201_CREATED,
    response_model=ProjectRead,
)

def create_project(
    data: ProjectCreate,
    membership: MemberDep,
    db: DbSession,
):

    """Store a new project, with a new id."""
    project = Project(
        workspace_id=membership.workspace_id,
        **data.model_dump()
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get(
    "/workspaces/{workspace_id}/projects",
    response_model=list[ProjectRead],
)

def list_projects(
    membership: MemberDep,
    db: DbSession,
    limit: Limit = 10,
):
    """Give the projects, up to limit."""
    query = select(Project).where(
        Project.workspace_id
        == membership.workspace_id
    )
    # order_by(col) sorts the rows; limit(n) keeps n.
    return db.scalars(
        query.order_by(Project.id).limit(limit)
    ).all()

@router.get(
    "/projects/{project_id}",
    response_model=ProjectDetail,
)

def get_project(project: ProjectDep):
    """Give one project, or a 404."""
    return ProjectDetail.model_validate(project)

@router.patch(
    "/projects/{project_id}",
    response_model=ProjectRead,
)
def update_project(
    data: ProjectUpdate,
    project: ProjectDep,
    db: DbSession,
):
    """Change only the fields that were sent."""
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        # setattr(obj, name, value) sets obj.name = value.
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project

@router.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_project(
    project: OwnerProjectDep, db: DbSession
) -> None:
    """Delete a project."""
    db.delete(project)
    db.commit()
```

### `app/routers/tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/routers/tasks.py
from fastapi import (
    APIRouter,
    HTTPException,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dependencies import (
    DbSession,
    ProjectDep,
    TaskDep,
)
from app.models.membership import Membership
from app.models.task import Task
from app.schemas.task import (
    TaskCreate,
    TaskRead,
    TaskUpdate,
)

router = APIRouter(tags=["tasks"])


def _check_assignee(
    db: Session,
    workspace_id: int,
    assignee_id: int | None,
) -> None:
    """Reject an assignee who isn't a member."""
    if assignee_id is None:
        return
    is_member = db.scalars(
        select(Membership).where(
            Membership.workspace_id
            == workspace_id,
            Membership.user_id == assignee_id,
        )
    ).first()

    if is_member is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Assignee must be a member of the"
                " workspace"
            ),
        )

@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskRead,
)

def create_task(
    data: TaskCreate,
    project: ProjectDep,
    db: DbSession,
):
    """Add a task to a project."""
    _check_assignee(
        db, project.workspace_id, data.assignee_id
    )
    task = Task(
        project_id=project.id, **data.model_dump()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@router.get(
    "/projects/{project_id}/tasks",
    response_model=list[TaskRead],
)

def list_tasks(
    project: ProjectDep, db: DbSession
):
    """Give a project's tasks, in id order."""
    return db.scalars(
        select(Task)
        .where(Task.project_id == project.id)
        .order_by(Task.id)
    ).all()

@router.get(
    "/tasks/{task_id}", response_model=TaskRead
)

def get_task(task: TaskDep):
    """Give one task, or a 404."""
    return task

@router.patch(
    "/tasks/{task_id}", response_model=TaskRead
)

def update_task(
    data: TaskUpdate, task: TaskDep, db: DbSession
):
    """Change only the fields that were sent."""
    _check_assignee(
        db,
        task.project.workspace_id,
        data.assignee_id,
    )
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task

@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

def delete_task(
    task: TaskDep, db: DbSession
) -> None:
    """Delete a task."""
    db.delete(task)
    db.commit()
```

## Validate

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces @practice/day-09/04-scoping-projects-and-tasks/acme.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA POST /workspaces/1/members @practice/day-09/04-scoping-projects-and-tasks/bob.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $BOB POST /workspaces/1/projects @practice/day-09/04-scoping-projects-and-tasks/alpha.json
```

Expected:

```text
{"id":1,"name":"Alpha","description":null,"status":"active"}
201
```

```bash
source scripts/dev-users.sh && call $BOB PATCH /projects/1 @practice/day-09/04-scoping-projects-and-tasks/by-bob.json
```

Expected:

```text
{"id":1,"name":"Alpha","description":"By Bob","status":"active"}
200
```

```bash
source scripts/dev-users.sh && call $BOB DELETE /projects/1
```

Expected:

```text
{"detail":"Only workspace owners can do this"}
403
```

```bash
source scripts/dev-users.sh && call $CAROL GET /projects/1
```

Expected:

```text
{"detail":"Project not found"}
404
```

```bash
source scripts/dev-users.sh && call $CAROL POST /workspaces/1/projects @practice/day-09/04-scoping-projects-and-tasks/intruder.json
```

Expected:

```text
{"detail":"Workspace not found"}
404
```

```bash
source scripts/dev-users.sh && call $ANA POST /projects/1/tasks @practice/day-09/04-scoping-projects-and-tasks/one.json > /dev/null
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-09/04-scoping-projects-and-tasks/carol-assignee.json
```

Expected:

```text
{"detail":"Assignee must be a member of the workspace"}
422
```

```bash
source scripts/dev-users.sh && call $ANA PATCH /tasks/1 @practice/day-09/04-scoping-projects-and-tasks/bob-assignee.json
```

Expected:

```text
{"id":1,"project_id":1,"title":"One","description":null,"status":"todo","priority":"medium","assignee_id":2,"due_date":null}
200
```

```bash
source scripts/dev-users.sh && call $CAROL GET /tasks/1
```

Expected:

```text
{"detail":"Task not found"}
404
```

```bash
source scripts/dev-users.sh && call $ANA DELETE /projects/1
```

Expected:

```text
204
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Every lookup includes the user's membership | `True` |  | `# path: fastapi-in-14-days/practice/day-09/04-scoping-projects-and-tasks/scope_bug.py`<br>`team = members[project["workspace_id"]]`<br>`if user not in team:`<br>`return None` |
| The assignee must be a member of the workspace, not just a user | `True` | `return assignee_id in users` | `# path: fastapi-in-14-days/practice/day-09/04-scoping-projects-and-tasks/assignee_bug.py`<br>`return assignee_id in members[workspace_id]` |

## Exercise

**find_task** (`exercise_1_find_task.py`)

- Given: task 1 is in project 1, project 1 is in workspace 1, and only ana is a member
- Task: write find_task(task_id, user), which returns the task id only for a member of its project's workspace, else None; print it for ana and carol
- Expected: `1 / None` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-09/04-scoping-projects-and-tasks/exercise_1_find_task.py
task_project = {1: 1}
project_workspace = {1: 1}
members = {1: {"ana"}}

def find_task(task_id: int, user: str):
    """The task id, for a member; else None."""
    project_id = task_project[task_id]
    workspace_id = project_workspace[project_id]

    if user in members[workspace_id]:
        return task_id
    return None

print(find_task(1, "ana"))
print(find_task(1, "carol"))
```

</details>

## Recap

1. **How does the query in get project or four oh four make the four oh four for outsiders automatic?**
   It joins the user's membership. For an outsider there's no row, so no project.
2. **Why does deleting a project answer four oh three for Bob but four oh four for Carol?**
   Owner project dep first asks for project dep. Carol fails that, so four oh four. Bob passes it, then fails the owner check.
3. **Which dependency would you change if members of two workspaces should share a project?**
   get project or four oh four, whose query decides who can reach a project.

## Try it

In slash docs, log in as Bob and try every project endpoint on Ana's project.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
