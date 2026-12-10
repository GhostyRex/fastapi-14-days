import pytest

TASKS = [
    {"title": "Write spec", "priority": "high", "due_date": "2030-03-01"},
    {"title": "Fix login bug", "due_date": "2030-01-01"},
    {"title": "Deploy", "status": "done", "priority": "high"},
    {"title": "Review login page", "priority": "low", "due_date": "2030-02-01"},
]


@pytest.fixture
def project_id(auth_client, workspace_id):
    project = auth_client.post(f"/workspaces/{workspace_id}/projects", json={"name": "Alpha"})
    project_id = project.json()["id"]
    for task in TASKS:
        auth_client.post(f"/projects/{project_id}/tasks", json=task)
    return project_id


def _titles(response):
    return [task["title"] for task in response.json()["items"]]


def test_pages_report_the_total(auth_client, project_id):
    page = auth_client.get(f"/projects/{project_id}/tasks?limit=2").json()
    assert len(page["items"]) == 2
    assert (page["total"], page["limit"], page["offset"]) == (4, 2, 0)


def test_offset_skips_items(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?limit=2&offset=2")
    assert _titles(response) == ["Deploy", "Review login page"]


def test_limit_and_offset_are_bounded(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    assert auth_client.get(f"{url}?limit=0").status_code == 422
    assert auth_client.get(f"{url}?limit=101").status_code == 422
    assert auth_client.get(f"{url}?offset=-1").status_code == 422


def test_filter_by_status(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?status=todo")
    assert response.json()["total"] == 3


def test_filter_by_priority(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?priority=high")
    assert _titles(response) == ["Write spec", "Deploy"]


def test_filters_combine(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?status=todo&priority=high")
    assert _titles(response) == ["Write spec"]


def test_search_ignores_case(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?q=LOGIN")
    assert _titles(response) == ["Fix login bug", "Review login page"]


def test_filter_by_assignee(auth_client, make_client, workspace_id, project_id):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    auth_client.patch("/tasks/3", json={"assignee_id": bob_id})
    response = auth_client.get(f"/projects/{project_id}/tasks?assignee_id={bob_id}")
    assert _titles(response) == ["Deploy"]


def test_sort_by_due_date_puts_missing_dates_last(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?sort=due_date")
    assert _titles(response) == ["Fix login bug", "Review login page", "Write spec", "Deploy"]


def test_sort_descending(auth_client, project_id):
    response = auth_client.get(f"/projects/{project_id}/tasks?sort=-due_date")
    assert _titles(response) == ["Write spec", "Review login page", "Fix login bug", "Deploy"]


def test_unknown_sort_and_status_are_rejected(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    assert auth_client.get(f"{url}?sort=title").status_code == 422
    assert auth_client.get(f"{url}?status=finished").status_code == 422
