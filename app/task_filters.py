from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy import Select

from app.models.task import Task
from app.schemas.task import TaskPriority, TaskStatus


class TaskSort(StrEnum):
    created_at = "created_at"
    created_at_desc = "-created_at"
    due_date = "due_date"
    due_date_desc = "-due_date"


SORT_ORDER = {
    TaskSort.created_at: (Task.created_at.asc(), Task.id.asc()),
    TaskSort.created_at_desc: (Task.created_at.desc(), Task.id.desc()),
    TaskSort.due_date: (Task.due_date.asc().nulls_last(), Task.id.asc()),
    TaskSort.due_date_desc: (Task.due_date.desc().nulls_last(), Task.id.desc()),
}


@dataclass
class TaskFilters:
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    q: str | None = None
    sort: TaskSort = TaskSort.created_at

    def apply(self, query: Select) -> Select:
        if self.status is not None:
            query = query.where(Task.status == self.status)
        if self.priority is not None:
            query = query.where(Task.priority == self.priority)
        if self.assignee_id is not None:
            query = query.where(Task.assignee_id == self.assignee_id)
        if self.q is not None:
            query = query.where(Task.title.icontains(self.q, autoescape=True))
        return query.order_by(*SORT_ORDER[self.sort])


def get_task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    sort: TaskSort = TaskSort.created_at,
) -> TaskFilters:
    return TaskFilters(
        status=status, priority=priority, assignee_id=assignee_id, q=q, sort=sort
    )


TaskFiltersDep = Annotated[TaskFilters, Depends(get_task_filters)]
