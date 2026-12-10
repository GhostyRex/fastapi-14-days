def _make_task(client, workspace_id):
    project = client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    project_id = project.json()["id"]
    return client.post(f"/projects/{project_id}/tasks", json={"title": "Write spec"}).json()["id"]


def _actions(client, workspace_id, query=""):
    response = client.get(f"/workspaces/{workspace_id}/activity{query}")
    return [(item["action"], item["detail"]) for item in response.json()["items"]]


def test_creating_a_task_records_activity(auth_client, workspace_id):
    _make_task(auth_client, workspace_id)
    assert _actions(auth_client, workspace_id) == [("task.created", "Write spec")]


def test_completing_a_task_records_activity(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    assert _actions(auth_client, workspace_id) == [
        ("task.completed", "Write spec"),
        ("task.created", "Write spec"),
    ]


def test_other_status_changes_are_not_recorded(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert _actions(auth_client, workspace_id) == [("task.created", "Write spec")]


def test_completing_twice_records_once(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    completed = [a for a in _actions(auth_client, workspace_id) if a[0] == "task.completed"]
    assert len(completed) == 1


def test_activity_is_paged(auth_client, workspace_id):
    task_id = _make_task(auth_client, workspace_id)
    auth_client.patch(f"/tasks/{task_id}", json={"status": "done"})
    page = auth_client.get(f"/workspaces/{workspace_id}/activity?limit=1").json()
    assert (page["total"], len(page["items"])) == (2, 1)


def test_outsider_cannot_read_activity(make_client, workspace_id):
    carol = make_client("carol@example.com", "Carol")
    assert carol.get(f"/workspaces/{workspace_id}/activity").status_code == 404
