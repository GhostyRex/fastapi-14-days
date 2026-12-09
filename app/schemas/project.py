from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.task import TaskRead


class ProjectStatus(StrEnum):
    active = "active"
    archived = "archived"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = ProjectStatus.active


class ProjectUpdate(BaseModel):
    # Required columns are typed `str`, so an explicit null is rejected (see TaskUpdate).
    name: str = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    status: ProjectStatus = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None
    status: ProjectStatus


class ProjectDetail(ProjectRead):
    tasks: list[TaskRead] = []
