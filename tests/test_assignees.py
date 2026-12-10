def _new_project(client, workspace_id):
    project = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    return project.json()["id"]


def test_assignee_must_be_a_member_when_creating_a_task(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    project_id = _new_project(auth_client, workspace_id)
    task = {"title": "One", "assignee_id": bob_id}
    assert auth_client.post(f"/projects/{project_id}/tasks", json=task).status_code == 422


def test_a_member_can_be_assigned_when_creating_a_task(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    project_id = _new_project(auth_client, workspace_id)
    task = {"title": "One", "assignee_id": bob_id}
    response = auth_client.post(f"/projects/{project_id}/tasks", json=task)
    assert response.status_code == 201
    assert response.json()["assignee_id"] == bob_id
