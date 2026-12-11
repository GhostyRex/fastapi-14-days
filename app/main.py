from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.cors import add_cors
from app.core.docs import DESCRIPTION, OPENAPI_TAGS, customize_openapi
from app.core.errors import register_error_handlers
from app.core.logging_config import add_request_logging, configure_logging
from app.dependencies import get_current_user
from app.routers import activity, auth, comments, projects, tasks, users, workspaces

configure_logging(settings.log_level)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
)
register_error_handlers(app)
customize_openapi(app)
add_request_logging(app)
add_cors(app, settings.cors_origins)

protected = [Depends(get_current_user)]

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workspaces.router, dependencies=protected)
app.include_router(projects.router, dependencies=protected)
app.include_router(tasks.router, dependencies=protected)
app.include_router(comments.router, dependencies=protected)
app.include_router(activity.router, dependencies=protected)


@app.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}
