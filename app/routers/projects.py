from itertools import count

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/projects", tags=["projects"])

_projects: dict[int, dict] = {}
_ids = count(1)


class ProjectIn(BaseModel):
    name: str
    description: str | None = None


def _find(project_id: int) -> dict:
    project = _projects.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects(limit: int = 10) -> list[dict]:
    return list(_projects.values())[:limit]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectIn) -> dict:
    project_id = next(_ids)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.get("/{project_id}")
def get_project(project_id: int) -> dict:
    return _find(project_id)


@router.put("/{project_id}")
def replace_project(project_id: int, data: ProjectIn) -> dict:
    _find(project_id)
    project = {"id": project_id, **data.model_dump()}
    _projects[project_id] = project
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int) -> None:
    _find(project_id)
    del _projects[project_id]
