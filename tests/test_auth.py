from sqlalchemy import select

from app.core.security import hash_password, verify_password
from app.models.user import User

REGISTRATION = {
    "email": "ana@example.com",
    "full_name": "Ana Silva",
    "password": "s3cret-pass",
}


def test_register_returns_the_user_without_any_password(client):
    response = client.post("/auth/register", json=REGISTRATION)
    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "ana@example.com", "full_name": "Ana Silva"}
    assert "password" not in response.text


def test_password_is_stored_as_a_hash(client, db):
    client.post("/auth/register", json=REGISTRATION)
    user = db.scalars(select(User)).one()
    assert user.hashed_password != "s3cret-pass"
    assert user.hashed_password.startswith("$argon2id$")


def test_invalid_email_is_rejected(client):
    response = client.post("/auth/register", json={**REGISTRATION, "email": "not-an-email"})
    assert response.status_code == 422


def test_password_hashing_round_trip():
    hashed = hash_password("s3cret-pass")
    assert verify_password("s3cret-pass", hashed)
    assert not verify_password("wrong", hashed)
