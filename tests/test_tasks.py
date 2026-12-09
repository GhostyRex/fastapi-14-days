import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.task import Task


def _make_project(client, name="Alpha"):
    return client.post("/projects", json={"name": name}).json()["id"]


def test_created_task_appears_nested_in_project(client):
    project_id = _make_project(client)
    response = client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert response.status_code == 201
    project = client.get(f"/projects/{project_id}").json()
    assert [task["title"] for task in project["tasks"]] == ["Write spec"]


def test_task_for_missing_project_returns_404(client):
    response = client.post("/projects/999/tasks", json={"title": "Orphan"})
    assert response.status_code == 404


def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_a_project_deletes_its_tasks(client, db):
    project_id = _make_project(client)
    client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"})
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert db.scalars(select(Task)).all() == []
