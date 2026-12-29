# path: fastapi-in-14-days/check_server.py
"""A tiny app that proves the setup works."""
# FastAPI() makes a web app called app.
from fastapi import FastAPI

app = FastAPI()


# @app.get("/health") answers GET /health:
@app.get("/health")
def health():
    """Say that the setup works."""
    return {"setup": "ok"}
