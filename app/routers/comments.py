from fastapi import APIRouter, status
from sqlalchemy import select

from app.dependencies import CurrentUser, DbSession, TaskDep
from app.models.comment import Comment
from app.schemas.comment import CommentCreate, CommentRead

router = APIRouter(tags=["comments"])


@router.post(
    "/tasks/{task_id}/comments",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentRead,
)
def create_comment(data: CommentCreate, task: TaskDep, user: CurrentUser, db: DbSession):
    comment = Comment(task_id=task.id, author_id=user.id, body=data.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/tasks/{task_id}/comments", response_model=list[CommentRead])
def list_comments(task: TaskDep, db: DbSession):
    return db.scalars(select(Comment).where(Comment.task_id == task.id).order_by(Comment.id)).all()
