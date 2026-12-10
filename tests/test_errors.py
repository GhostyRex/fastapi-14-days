def test_not_found_uses_the_error_format(auth_client):
    response = auth_client.get("/projects/999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Project not found"}}


def test_missing_token_uses_the_error_format(client):
    response = client.get("/users/me")
    assert response.status_code == 401
    assert response.json() == {"error": {"code": "unauthorized", "message": "Not authenticated"}}
    assert response.headers["www-authenticate"] == "Bearer"


def test_duplicate_email_uses_the_error_format(client):
    registration = {"email": "ana@example.com", "full_name": "Ana", "password": "s3cret-pass"}
    client.post("/auth/register", json=registration)
    response = client.post("/auth/register", json=registration)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_validation_errors_name_the_bad_field(auth_client, workspace_id):
    response = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "ab"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "body.name"


def test_unknown_route_uses_the_error_format(client):
    response = client.get("/nowhere")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.main import app


def _call_temporary_route(handler):
    app.add_api_route("/__temporary", handler)
    try:
        return TestClient(app, raise_server_exceptions=False).get("/__temporary")
    finally:
        app.router.routes.pop()


def test_uncaught_integrity_error_is_a_409_without_sql():
    def handler():
        raise IntegrityError("INSERT INTO secret_table", {}, Exception("UNIQUE failed: secret.x"))

    response = _call_temporary_route(handler)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert "secret" not in response.text


def test_unexpected_crash_is_a_500_without_details():
    def handler():
        raise RuntimeError("secret internal detail")

    response = _call_temporary_route(handler)
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "Internal server error"}
    }
