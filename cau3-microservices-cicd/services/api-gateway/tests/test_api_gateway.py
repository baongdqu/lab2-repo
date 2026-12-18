import importlib.util
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

TASK_SERVICE_DIR = Path(__file__).resolve().parents[2] / "task-service"

from app.main import create_app as create_gateway_app


def _make_upstream_client(tmp_path):
    # Load task-service by explicit path without colliding with api-gateway's app package.
    store_spec = importlib.util.spec_from_file_location(
        "task_service_store", TASK_SERVICE_DIR / "app" / "store.py"
    )
    store_mod = importlib.util.module_from_spec(store_spec)
    prev_app_store = sys.modules.get("app.store")
    sys.modules["app.store"] = store_mod
    store_spec.loader.exec_module(store_mod)

    main_spec = importlib.util.spec_from_file_location(
        "task_service_main", TASK_SERVICE_DIR / "app" / "main.py"
    )
    main_mod = importlib.util.module_from_spec(main_spec)
    main_spec.loader.exec_module(main_mod)
    if prev_app_store is None:
        sys.modules.pop("app.store", None)
    else:
        sys.modules["app.store"] = prev_app_store

    backend_app = main_mod.create_app(db_path=str(tmp_path / "gateway_test.db"))
    transport = httpx.ASGITransport(app=backend_app)
    return httpx.AsyncClient(transport=transport, base_url="http://task-service:8000")


def test_gateway_health_and_ready_with_live_upstream(tmp_path):
    upstream = _make_upstream_client(tmp_path)
    gateway = TestClient(create_gateway_app(http_client=upstream))

    health = gateway.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "api-gateway"}

    ready = gateway.get("/ready")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "upstream": "ok"}


def test_gateway_ready_returns_503_when_upstream_unavailable():
    def failing_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("upstream down")

    broken_client = httpx.AsyncClient(
        transport=httpx.MockTransport(failing_handler),
        base_url="http://task-service:8000",
    )
    gateway = TestClient(create_gateway_app(http_client=broken_client))

    ready = gateway.get("/ready")
    assert ready.status_code == 503
    assert ready.json()["status"] == "degraded"


def test_gateway_proxies_tasks_and_renders_html_dashboard(tmp_path):
    upstream = _make_upstream_client(tmp_path)
    gateway = TestClient(create_gateway_app(http_client=upstream))

    created = gateway.post(
        "/api/tasks",
        json={"title": "Deploy to K8s", "owner": "nhom-dev"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    listed = gateway.get("/api/tasks")
    assert listed.status_code == 200
    assert any(t["title"] == "Deploy to K8s" for t in listed.json())

    patched = gateway.patch(f"/api/tasks/{task_id}", json={"done": True})
    assert patched.status_code == 200
    assert patched.json()["done"] is True

    dashboard = gateway.get("/")
    assert dashboard.status_code == 200
    assert "text/html" in dashboard.headers["content-type"]
    assert "Deploy to K8s" in dashboard.text
