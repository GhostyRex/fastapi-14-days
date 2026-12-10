import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.cors import add_cors


def test_requests_are_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="workbase.requests"):
        client.get("/health")
    assert any("GET /health -> 200" in record.getMessage() for record in caplog.records)


def _cors_client(origins):
    app = FastAPI()
    add_cors(app, origins)

    @app.get("/ping")
    def ping():
        return {"ok": True}

    return TestClient(app)


def test_cors_allows_a_configured_origin():
    client = _cors_client(["http://localhost:3000"])
    response = client.get("/ping", headers={"Origin": "http://localhost:3000"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_ignores_other_origins():
    client = _cors_client(["http://localhost:3000"])
    response = client.get("/ping", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_is_off_without_configured_origins():
    response = _cors_client([]).get("/ping", headers={"Origin": "http://localhost:3000"})
    assert "access-control-allow-origin" not in response.headers
