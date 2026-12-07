import json
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import observability


def test_metrics_auth_events_and_openapi(monkeypatch, caplog):
    monkeypatch.setattr(observability.settings, "metrics_token", "test-only")
    monkeypatch.setattr(observability, "postgres_reachable", lambda: False)
    app = FastAPI()

    @app.get("/example/{item}")
    def example(item: str):
        return {"item": item}

    original = app.openapi()
    app.openapi_schema = None
    observability.install_observability(app)
    with TestClient(app) as client, caplog.at_level(logging.INFO, "chaskipe.events"):
        example = client.get("/example/private-value?token=private-token")
        assert example.json() == {"item": "private-value"}
        request_id = example.headers["x-request-id"]
        assert len(request_id) == 32
        assert client.get("/does-not-exist").status_code == 404
        assert client.get("/ops/metrics").status_code == 401
        response = client.get("/ops/metrics", headers={"Authorization": "Bearer test-only"})
    assert response.status_code == 200
    assert 'chaskipe_http_requests_total{status="200"} 1' in response.text
    assert 'chaskipe_http_requests_total{status="404"} 1' in response.text
    assert 'chaskipe_http_request_duration_seconds_bucket{le="+Inf"} 2' in response.text
    assert "chaskipe_postgres_up 0" in response.text
    assert app.openapi() == original
    records = [record.message for record in caplog.records if record.name == "chaskipe.events"]
    events = [json.loads(message) for message in records]
    assert {event["level"] for event in events} == {"INFO", "WARNING", "ERROR"}
    assert any(
        event.get("route") == "/example/{item}" and event.get("request_id") == request_id
        for event in events
    )
    assert all("private-value" not in message and "private-token" not in message for message in records)


def test_metrics_disabled_without_token(monkeypatch):
    monkeypatch.setattr(observability.settings, "metrics_token", "")
    app = FastAPI()
    observability.install_observability(app)
    with TestClient(app) as client:
        assert client.get("/ops/metrics").status_code == 404
