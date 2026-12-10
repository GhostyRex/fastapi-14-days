from fastapi import FastAPI

from app.core.config import settings
from app.routers import auth, projects, tasks

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
