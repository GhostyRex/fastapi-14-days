def test_a_task_can_be_read_by_id(auth_client, workspace_id):
    project = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    task = auth_client.post(f"/projects/{project.json()['id']}/tasks", json={"title": "One"})
    response = auth_client.get(f"/tasks/{task.json()['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "One"
