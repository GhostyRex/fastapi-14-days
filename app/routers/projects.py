from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.project import Project
from app.models.task import Task
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.task import TaskCreate, TaskRead

router = APIRouter(prefix="/projects", tags=["projects"])

DbSession = Annotated[Session, Depends(get_db)]


def _find(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return db.scalars(select(Project).order_by(Project.id).limit(limit)).all()


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate, db: DbSession):
    project = Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: DbSession):
    project = db.scalars(
        select(Project).options(selectinload(Project.tasks)).where(Project.id == project_id)
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(project_id: int, data: ProjectCreate, db: DbSession):
    project = _find(db, project_id)
    for field, value in data.model_dump().items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate, db: DbSession):
    project = _find(db, project_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: DbSession) -> None:
    project = _find(db, project_id)
    db.delete(project)
    db.commit()


@router.post("/{project_id}/tasks", status_code=status.HTTP_201_CREATED, response_model=TaskRead)
def create_task(project_id: int, data: TaskCreate, db: DbSession):
    _find(db, project_id)
    task = Task(project_id=project_id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
