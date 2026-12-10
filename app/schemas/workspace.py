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
