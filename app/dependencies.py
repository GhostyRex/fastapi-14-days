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
