from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.core.security import create_access_token, decode_access_token


def _get_me(client, token):
    return client.get("/users/me", headers={"Authorization": f"Bearer {token}"})


def test_malformed_token_is_rejected(client):
    assert _get_me(client, "not-a-token").status_code == 401


def test_expired_token_is_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "access_token_expire_minutes", -5)
    assert _get_me(client, create_access_token(1)).status_code == 401


def test_token_for_a_deleted_user_is_rejected(client):
    assert _get_me(client, create_access_token(999)).status_code == 401


def test_token_signed_with_another_key_is_rejected(client, make_client):
    make_client("ana@example.com", "Ana")  # user 1 exists
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    forged = jwt.encode({"sub": "1", "exp": expires}, "x" * 32, algorithm="HS256")
    assert _get_me(client, forged).status_code == 401


def test_decoding_garbage_returns_none():
    assert decode_access_token("garbage") is None
