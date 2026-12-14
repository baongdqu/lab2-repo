import os

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.store import TaskStore


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    owner: str = Field(default="devops-team", min_length=1, max_length=100)

    @field_validator("title", "owner")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class TaskUpdate(BaseModel):
    done: bool


def create_app(db_path: str | None = None) -> FastAPI:
    resolved_db = db_path or os.environ.get("DB_PATH", "/tmp/tasks.db")
    store = TaskStore(resolved_db)
    app = FastAPI(title="NT548 Task Service", version="1.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "task-service"}

    @app.get("/ready")
    def ready() -> dict[str, str]:
        store.ping()
        return {"status": "ready"}

    @app.get("/tasks")
    def list_tasks() -> list[dict]:
        return store.list_tasks()

    @app.post("/tasks", status_code=status.HTTP_201_CREATED)
    def create_task(payload: TaskCreate) -> dict:
        return store.create_task(title=payload.title, owner=payload.owner)

    @app.patch("/tasks/{task_id}")
    def update_task(task_id: int, payload: TaskUpdate) -> dict:
        updated = store.update_task(task_id=task_id, done=payload.done)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found",
            )
        return updated

    @app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: int) -> None:
        if not store.delete_task(task_id=task_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found",
            )

    return app


app = create_app()
