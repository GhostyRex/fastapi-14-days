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
