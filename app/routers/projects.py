from itertools import count
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(data: ProjectCreate) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, "internal_note": "created via api", **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}", response_model=ProjectRead)
def replace_project(project_id: int, data: ProjectCreate) -> dict:
    project = {**_find(project_id), **data.model_dump()}
    _projects[project_id] = project
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate) -> dict:
    project = _find(project_id)
    project.update(data.model_dump(exclude_unset=True))
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
