from fastapi import FastAPI

from app.core.config import settings
from app.routers import projects

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(projects.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
