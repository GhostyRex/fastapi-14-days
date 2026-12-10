from sqlalchemy import select

from app.models.comment import Comment


def _make_task(client, workspace_id):
    project_id = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"}).json()["id"]
    return client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]


def test_author_comes_from_the_token_not_the_body(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    task_id = _make_task(auth_client, workspace_id)
    response = bob.post(f"/tasks/{task_id}/comments", json={"body": "Looks good", "author_id": 1})
    assert response.status_code == 201
    assert response.json()["author_id"] == bob_id
    assert response.json()["body"] == "Looks good"


def test_comments_are_listed_oldest_first(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "First"})
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "Second"})
    response = auth_client.get(f"/tasks/{task_id}/comments")
    assert [comment["body"] for comment in response.json()] == ["First", "Second"]


def test_outsider_cannot_read_or_write_comments(auth_client, make_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    carol = make_client("carol@example.com", "Carol")
    assert carol.get(f"/tasks/{task_id}/comments").status_code == 404
    assert carol.post(f"/tasks/{task_id}/comments", json={"body": "Hi"}).status_code == 404


def test_empty_comment_is_rejected(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    response = auth_client.post(f"/tasks/{task_id}/comments", json={"body": ""})
    assert response.status_code == 422


def test_comment_on_a_missing_task_is_404(auth_client):
    assert auth_client.post("/tasks/999/comments", json={"body": "Hi"}).status_code == 404


def test_deleting_a_task_deletes_its_comments(auth_client, db, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.post(f"/tasks/{task_id}/comments", json={"body": "Bye"})
    assert auth_client.delete(f"/tasks/{task_id}").status_code == 204
    assert db.scalars(select(Comment)).all() == []
