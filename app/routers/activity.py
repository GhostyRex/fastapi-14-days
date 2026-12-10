from fastapi import APIRouter
from sqlalchemy import select

from app.dependencies import DbSession, MemberDep
from app.models.activity_log import ActivityLog
from app.pagination import Page, PaginationDep, paginate
from app.schemas.activity import ActivityRead

router = APIRouter(tags=["activity"])


@router.get("/workspaces/{workspace_id}/activity", response_model=Page[ActivityRead])
def list_activity(membership: MemberDep, db: DbSession, page: PaginationDep):
    query = select(ActivityLog).where(ActivityLog.workspace_id == membership.workspace_id)
    return paginate(db, query.order_by(ActivityLog.id.desc()), page)
