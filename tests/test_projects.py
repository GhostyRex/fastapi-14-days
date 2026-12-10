def _projects_url(workspace_id):
    return f"/workspaces/{workspace_id}/projects"


def test_create_project(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }


def test_response_hides_internal_fields(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    assert "internal_note" not in response.json()


def test_short_name_is_rejected(auth_client, workspace_id):
    response = auth_client.post(_projects_url(workspace_id), json={"name": "ab"})
    assert response.status_code == 422


def test_missing_project_returns_404(auth_client):
    assert auth_client.get("/projects/999").status_code == 404


def test_null_name_is_rejected_on_patch(auth_client, workspace_id):
    project_id = auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"}).json()["id"]
    response = auth_client.patch(f"/projects/{project_id}", json={"name": None})
    assert response.status_code == 422


def test_list_projects_of_a_workspace(auth_client, workspace_id):
    auth_client.post(_projects_url(workspace_id), json={"name": "Alpha"})
    auth_client.post(_projects_url(workspace_id), json={"name": "Bravo"})
    response = auth_client.get(_projects_url(workspace_id))
    assert [project["name"] for project in response.json()] == ["Alpha", "Bravo"]
