REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}
LOGIN = {"username": "ana@example.com", "password": "s3cret-pass"}


def _token(client):
    client.post("/auth/register", json=REGISTRATION)
    return client.post("/auth/login", data=LOGIN).json()["access_token"]


def test_login_returns_a_bearer_token(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data=LOGIN)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_wrong_password_is_rejected(client):
    client.post("/auth/register", json=REGISTRATION)
    response = client.post("/auth/login", data={**LOGIN, "password": "wrong-pass"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect email or password"


def test_unknown_email_gets_the_same_answer(client):
    response = client.post("/auth/login", data={**LOGIN, "username": "nobody@example.com"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect email or password"


def test_token_opens_the_me_endpoint(client):
    token = _token(client)
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_protected_routes_require_a_token(client):
    assert client.get("/workspaces").status_code == 401
    assert client.post("/workspaces", json={"name": "Acme"}).status_code == 401
    assert client.get("/projects/1").status_code == 401
    assert client.get("/tasks/1").status_code == 401
    assert client.get("/users/me").status_code == 401


def test_public_routes_stay_public(client):
    assert client.get("/health").status_code == 200
    assert client.post("/auth/register", json=REGISTRATION).status_code == 201


def test_patch_me_updates_only_the_name(auth_client):
    response = auth_client.patch("/users/me", json={"full_name": "New Name"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "New Name"
    assert response.json()["email"] == "tester@example.com"
