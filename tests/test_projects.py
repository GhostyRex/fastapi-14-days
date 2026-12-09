def test_create_project(client):
    response = client.post("/projects", json={"name": "Alpha"})
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }


def test_response_hides_internal_fields(client):
    response = client.post("/projects", json={"name": "Alpha"})
    assert "internal_note" not in response.json()


def test_short_name_is_rejected(client):
    response = client.post("/projects", json={"name": "ab"})
    assert response.status_code == 422


def test_missing_project_returns_404(client):
    response = client.get("/projects/999")
    assert response.status_code == 404
