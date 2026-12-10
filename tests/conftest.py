import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.activity import get_session_factory
from app.core import security
from app.core.database import Base, enable_sqlite_foreign_keys, get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Argon2 is slow on purpose. In tests we use cheap settings so the suite stays fast."""
    cheap = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),))
    monkeypatch.setattr(security, "_password_hash", cheap)


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    session = sessionmaker(bind=engine, autoflush=False)()
    yield session
    session.close()


@pytest.fixture
def client(engine):
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: TestingSession
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_client(client, db):
    """Returns a function that creates a user and a client logged in as that user."""

    def _make(email, full_name="Test User"):
        user = User(email=email, full_name=full_name, hashed_password="not-used")
        db.add(user)
        db.commit()
        token = create_access_token(user.id)
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def auth_client(make_client):
    return make_client("tester@example.com", "Tester")


@pytest.fixture
def workspace_id(auth_client):
    return auth_client.post("/workspaces", json={"name": "Acme"}).json()["id"]
