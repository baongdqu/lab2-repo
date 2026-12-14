from fastapi.testclient import TestClient

from app.main import create_app


def _make_client(tmp_path):
    db_file = tmp_path / "tasks.db"
    app = create_app(db_path=str(db_file))
    return TestClient(app)


def test_health_and_readiness(tmp_path):
    client = _make_client(tmp_path)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "task-service"}

    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready"}


def test_create_and_list_tasks(tmp_path):
    client = _make_client(tmp_path)

    created = client.post(
        "/tasks",
        json={"title": "Verify Checkov Gate", "owner": "dev-team"},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["id"] >= 1
    assert body["title"] == "Verify Checkov Gate"
    assert body["owner"] == "dev-team"
    assert body["done"] is False

    listed = client.get("/tasks")
    assert listed.status_code == 200
    items = listed.json()
    assert len(items) == 1
    assert items[0]["title"] == "Verify Checkov Gate"


def test_update_and_delete_task(tmp_path):
    client = _make_client(tmp_path)
    created = client.post("/tasks", json={"title": "Run Taskcat", "owner": "ops"}).json()
    task_id = created["id"]

    updated = client.patch(f"/tasks/{task_id}", json={"done": True})
    assert updated.status_code == 200
    assert updated.json()["done"] is True

    deleted = client.delete(f"/tasks/{task_id}")
    assert deleted.status_code == 204

    missing = client.patch(f"/tasks/{task_id}", json={"done": False})
    assert missing.status_code == 404


def test_rejects_blank_title(tmp_path):
    client = _make_client(tmp_path)
    resp = client.post("/tasks", json={"title": "   ", "owner": "ops"})
    assert resp.status_code == 422
