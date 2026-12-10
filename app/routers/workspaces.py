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
