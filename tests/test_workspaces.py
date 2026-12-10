def _me(client):
    return client.get("/users/me").json()["id"]


def test_creator_becomes_the_first_owner(auth_client):
    response = auth_client.post("/workspaces", json={"name": "Acme"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "Acme", "role": "owner"}
    members = auth_client.get("/workspaces/1").json()["members"]
    assert [(m["user_id"], m["role"]) for m in members] == [(_me(auth_client), "owner")]


def test_list_shows_only_my_workspaces(auth_client, make_client):
    auth_client.post("/workspaces", json={"name": "Acme"})
    bob = make_client("bob@example.com", "Bob")
    assert bob.get("/workspaces").json() == []
    assert len(auth_client.get("/workspaces").json()) == 1


def test_someone_elses_workspace_is_a_404(make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 404


def test_owner_can_add_a_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    response = auth_client.post(url, json={"email": "bob@example.com"})
    assert response.status_code == 201
    assert response.json()["role"] == "member"
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 200


def test_member_cannot_add_members(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    make_client("carol@example.com", "Carol")
    url = f"/workspaces/{workspace_id}/members"
    auth_client.post(url, json={"email": "bob@example.com"})
    response = bob.post(url, json={"email": "carol@example.com"})
    assert response.status_code == 403


def test_unknown_user_cannot_be_added(auth_client, workspace_id):
    url = f"/workspaces/{workspace_id}/members"
    assert auth_client.post(url, json={"email": "nobody@example.com"}).status_code == 404


def test_adding_the_same_member_twice_is_a_conflict(auth_client, make_client, workspace_id):
    make_client("bob@example.com", "Bob")
    url = f"/workspaces/{workspace_id}/members"
    assert auth_client.post(url, json={"email": "bob@example.com"}).status_code == 201
    assert auth_client.post(url, json={"email": "bob@example.com"}).status_code == 409


def test_last_owner_cannot_be_removed(auth_client, workspace_id):
    url = f"/workspaces/{workspace_id}/members/{_me(auth_client)}"
    response = auth_client.delete(url)
    assert response.status_code == 409
    assert response.json()["error"]["message"] == "A workspace needs at least one owner"


def test_owner_can_remove_a_member(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    auth_client.post(f"/workspaces/{workspace_id}/members", json={"email": "bob@example.com"})
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/{_me(bob)}")
    assert response.status_code == 204
    assert bob.get(f"/workspaces/{workspace_id}").status_code == 404


def test_outsider_cannot_create_projects_in_the_workspace(make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    response = bob.post(f"/workspaces/{workspace_id}/projects", json={"name": "Intruder"})
    assert response.status_code == 404
