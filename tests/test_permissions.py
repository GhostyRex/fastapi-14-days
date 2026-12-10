def _me(client):
    return client.get("/users/me").json()["id"]


def _add_member(owner, workspace_id, email):
    return owner.post(f"/workspaces/{workspace_id}/members", json={"email": email})


def _make_project(client, workspace_id):
    return client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"}).json()["id"]


def test_member_can_create_and_edit_projects_and_tasks(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add_member(auth_client, workspace_id, "bob@example.com")
    response = bob.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    assert response.status_code == 201
    project_id = response.json()["id"]
    assert bob.patch(f"/projects/{project_id}", json={"description": "By Bob"}).status_code == 200
    assert bob.post(f"/projects/{project_id}/tasks", json={"title": "One"}).status_code == 201


def test_member_cannot_delete_a_project(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add_member(auth_client, workspace_id, "bob@example.com")
    project_id = _make_project(auth_client, workspace_id)
    assert bob.delete(f"/projects/{project_id}").status_code == 403
    assert auth_client.delete(f"/projects/{project_id}").status_code == 204


def test_outsider_cannot_see_projects_or_tasks(auth_client, make_client, workspace_id):
    project_id = _make_project(auth_client, workspace_id)
    task_id = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]
    carol = make_client("carol@example.com", "Carol")
    for url in (f"/projects/{project_id}", f"/projects/{project_id}/tasks", f"/tasks/{task_id}"):
        assert carol.get(url).status_code == 404


def test_assignee_must_be_a_workspace_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    project_id = _make_project(auth_client, workspace_id)
    task_id = auth_client.post(f"/projects/{project_id}/tasks", json={"title": "One"}).json()["id"]
    assert auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": _me(bob)}).status_code == 422
    _add_member(auth_client, workspace_id, "bob@example.com")
    assert auth_client.patch(f"/tasks/{task_id}", json={"assignee_id": _me(bob)}).status_code == 200
