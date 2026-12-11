from fastapi import FastAPI

DESCRIPTION = """Workbase is a small project and task management API: users, workspaces with roles, projects, tasks and comments.

**How to try it:** register with `POST /auth/register`, log in with `POST /auth/login`, then click **Authorize** and enter your email and password. Every endpoint except `/health`, registration and login needs a token.
"""

OPENAPI_TAGS = [
    {"name": "auth", "description": "Register and log in. With `/health`, the only public endpoints."},
    {"name": "users", "description": "The logged-in user's own profile."},
    {"name": "workspaces", "description": "Workspaces, their members and roles. Only members can see a workspace."},
    {"name": "projects", "description": "Projects inside a workspace."},
    {"name": "tasks", "description": "Tasks inside a project, with filtering, sorting and pagination."},
    {"name": "comments", "description": "Discussion on a task."},
    {"name": "activity", "description": "A workspace's activity log, newest first."},
    {"name": "health", "description": "Is the service up?"},
]

# The shape of every error this API returns (see app/core/errors.py).
ERROR_SCHEMA = {
    "title": "ErrorResponse",
    "type": "object",
    "properties": {
        "error": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "examples": ["validation_error"]},
                "message": {"type": "string", "examples": ["Request validation failed"]},
                "details": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"field": {"type": "string"}, "message": {"type": "string"}},
                    },
                },
            },
            "required": ["code", "message"],
        }
    },
    "required": ["error"],
}


def customize_openapi(app: FastAPI) -> None:
    """Replace FastAPI's built-in 422 schema with the error format this API really uses."""
    original = app.openapi

    def custom_openapi():
        schema = original()
        schemas = schema.get("components", {}).get("schemas", {})
        if "HTTPValidationError" in schemas:
            schemas["HTTPValidationError"] = ERROR_SCHEMA
        return schema

    app.openapi = custom_openapi
