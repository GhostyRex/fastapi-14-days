from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activity import RecorderDep
from app.dependencies import CurrentUser, DbSession, ProjectDep, TaskDep
from app.models.membership import Membership
from app.models.task import Task
from app.pagination import Page, PaginationDep, paginate
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate
from app.task_filters import TaskFiltersDep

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
def create_task(
    data: TaskCreate, project: ProjectDep, user: CurrentUser, db: DbSession, recorder: RecorderDep
):
    _check_assignee(db, project.workspace_id, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    recorder.record(project.workspace_id, user.id, "task.created", task.title)
    return task


@router.get("/projects/{project_id}/tasks", response_model=Page[TaskRead])
def list_tasks(
    project: ProjectDep, db: DbSession, filters: TaskFiltersDep, page: PaginationDep
):
    query = filters.apply(select(Task).where(Task.project_id == project.id))
    return paginate(db, query, page)


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task: TaskDep):
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    data: TaskUpdate, task: TaskDep, user: CurrentUser, db: DbSession, recorder: RecorderDep
):
    workspace_id = task.project.workspace_id
    _check_assignee(db, workspace_id, data.assignee_id)
    just_completed = data.status == TaskStatus.done and task.status != TaskStatus.done
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    if just_completed:
        recorder.record(workspace_id, user.id, "task.completed", task.title)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task: TaskDep, db: DbSession) -> None:
    db.delete(task)
    db.commit()
