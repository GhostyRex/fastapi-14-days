def _me(client):
    return client.get("/users/me").json()["id"]


def _add(owner, workspace_id, email, role="member"):
    url = f"/workspaces/{workspace_id}/members"
    return owner.post(url, json={"email": email, "role": role})


def test_removing_an_unknown_member_is_a_404(auth_client, workspace_id):
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/999")
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Member not found"


def test_a_member_cannot_remove_members(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add(auth_client, workspace_id, "bob@example.com")
    response = bob.delete(f"/workspaces/{workspace_id}/members/{_me(auth_client)}")
    assert response.status_code == 403


def test_a_second_owner_lets_the_first_one_leave(auth_client, make_client, workspace_id):
    bob = make_client("bob@example.com", "Bob")
    _add(auth_client, workspace_id, "bob@example.com", role="owner")
    response = auth_client.delete(f"/workspaces/{workspace_id}/members/{_me(auth_client)}")
    assert response.status_code == 204
    assert bob.get(f"/workspaces/{workspace_id}").json()["role"] == "owner"
