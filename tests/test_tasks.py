import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.task import Task
from app.models.user import User


def _make_project(auth_client, name="Alpha"):
    return auth_client.post("/projects", json={"name": name}).json()["id"]


def _make_task(auth_client, title="Write spec"):
    project_id = _make_project(auth_client)
    return auth_client.post(f"/projects/{project_id}/tasks", json={"title": title}).json()["id"]


def test_created_task_appears_nested_in_project(auth_client):
    project_id = _make_project(auth_client)
    response = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert response.status_code == 201
    project = auth_client.get(f"/projects/{project_id}").json()
    assert [task["title"] for task in project["tasks"]] == ["Write spec"]


def test_task_for_missing_project_returns_404(auth_client):
    response = auth_client.post("/projects/999/tasks", json={"title": "Orphan"})
    assert response.status_code == 404


def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_a_project_deletes_its_tasks(auth_client, db):
    project_id = _make_project(auth_client)
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert auth_client.delete(f"/projects/{project_id}").status_code == 204
    assert db.scalars(select(Task)).all() == []


def test_list_tasks_for_a_project(auth_client):
    project_id = _make_project(auth_client)
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"})
    auth_client.post(f"/projects/{project_id}/tasks", json={"title": "Two"})
    response = auth_client.get(f"/projects/{project_id}/tasks")
    assert [task["title"] for task in response.json()] == ["One", "Two"]


def test_update_changes_only_the_sent_fields(auth_client):
    task_id = _make_task(auth_client)
    response = auth_client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["title"] == "Write spec"


def test_invalid_status_is_rejected(auth_client):
    task_id = _make_task(auth_client)
    response = auth_client.patch(f"/tasks/{task_id}", json={"status": "finished"})
    assert response.status_code == 422


def test_null_title_is_rejected(auth_client):
    task_id = _make_task(auth_client)
    response = auth_client.patch(f"/tasks/{task_id}", json={"title": None})
    assert response.status_code == 422


def test_missing_assignee_is_rejected(auth_client):
    task_id = _make_task(auth_client)
    response = auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": 999})
    assert response.status_code == 422
    assert response.json()["detail"] == "Assignee not found"


def test_existing_user_can_be_assigned(auth_client, db):
    user = User(email="ana@example.com", full_name="Ana", hashed_password="x")
    db.add(user)
    db.commit()
    task_id = _make_task(auth_client)
    response = auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": user.id})
    assert response.status_code == 200
    assert response.json()["assignee_id"] == user.id


def test_missing_task_returns_404(auth_client):
    assert auth_client.get("/tasks/999").status_code == 404


def test_delete_task(auth_client):
    task_id = _make_task(auth_client)
    assert auth_client.delete(f"/tasks/{task_id}").status_code == 204
    assert auth_client.get(f"/tasks/{task_id}").status_code == 404
