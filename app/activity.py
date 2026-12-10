import logging
from typing import Annotated

from fastapi import BackgroundTasks, Depends

from app.core.database import SessionLocal
from app.models.activity_log import ActivityLog

logger = logging.getLogger("workbase.activity")


def get_session_factory():
    return SessionLocal


def write_activity(session_factory, workspace_id: int, user_id: int, action: str, detail: str | None) -> None:
    """Runs after the response was sent, in its own session. A failure here must never crash anything."""
    try:
        with session_factory() as db:
            db.add(ActivityLog(workspace_id=workspace_id, user_id=user_id, action=action, detail=detail))
            db.commit()
    except Exception:
        logger.exception("Could not record activity %s", action)


class ActivityRecorder:
    def __init__(self, background: BackgroundTasks, session_factory) -> None:
        self.background = background
        self.session_factory = session_factory

    def record(self, workspace_id: int, user_id: int, action: str, detail: str | None = None) -> None:
        self.background.add_task(
            write_activity, self.session_factory, workspace_id, user_id, action, detail
        )


def get_recorder(
    background: BackgroundTasks, session_factory=Depends(get_session_factory)
) -> ActivityRecorder:
    return ActivityRecorder(background, session_factory)


RecorderDep = Annotated[ActivityRecorder, Depends(get_recorder)]
