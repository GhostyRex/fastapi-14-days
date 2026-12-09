from itertools import count

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import projects


@pytest.fixture(autouse=True)
def reset_store():
    projects._projects.clear()
    projects._ids = count(1)


@pytest.fixture
def client():
    return TestClient(app)
