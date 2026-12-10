from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.dependencies import get_current_user
from app.routers import auth, comments, projects, tasks, users, workspaces

app = FastAPI(title=settings.app_name, version=settings.app_version)
register_error_handlers(app)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
