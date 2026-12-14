import html
import os
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel


class TaskCreateRequest(BaseModel):
    title: str
    owner: str = "devops-team"


class TaskUpdateRequest(BaseModel):
    done: bool


def create_app(
    task_service_url: str | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> FastAPI:
    upstream_url = (
        task_service_url or os.environ.get("TASK_SERVICE_URL", "http://task-service:8000")
    ).rstrip("/")
    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(base_url=upstream_url, timeout=5.0)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        if owns_client:
            await client.aclose()

    app = FastAPI(title="NT548 API Gateway", version="1.0.0", lifespan=lifespan)

    async def _forward(
        method: str,
        path: str,
        json_body: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            resp = await client.request(method, path, json=json_body)
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Upstream task-service unreachable: {exc}",
            ) from exc
        if resp.status_code >= 400:
            detail: Any
            try:
                detail = resp.json().get("detail", resp.text)
            except ValueError:
                detail = resp.text
            raise HTTPException(status_code=resp.status_code, detail=detail)
        return resp

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "api-gateway"}

    @app.get("/ready")
    async def ready() -> JSONResponse:
        try:
            resp = await client.get("/ready")
            if resp.status_code == 200:
                return JSONResponse(
                    status_code=status.HTTP_200_OK,
                    content={"status": "ready", "upstream": "ok"},
                )
        except httpx.HTTPError:
            pass
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "degraded", "upstream": "unreachable"},
        )

    @app.get("/api/tasks")
    async def list_tasks() -> list[dict[str, Any]]:
        resp = await _forward("GET", "/tasks")
        return resp.json()

    @app.post("/api/tasks", status_code=status.HTTP_201_CREATED)
    async def create_task(payload: TaskCreateRequest) -> dict[str, Any]:
        resp = await _forward("POST", "/tasks", json_body=payload.model_dump())
        return resp.json()

    @app.patch("/api/tasks/{task_id}")
    async def update_task(task_id: int, payload: TaskUpdateRequest) -> dict[str, Any]:
        resp = await _forward("PATCH", f"/tasks/{task_id}", json_body=payload.model_dump())
        return resp.json()

    @app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    async def delete_task(task_id: int) -> Response:
        await _forward("DELETE", f"/tasks/{task_id}")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/", response_class=HTMLResponse)
    async def dashboard() -> str:
        tasks: list[dict[str, Any]] = []
        upstream_status = "healthy"
        try:
            resp = await _forward("GET", "/tasks")
            tasks = resp.json()
        except HTTPException:
            upstream_status = "unreachable"

        rows = "".join(
            f"<li><strong>#{int(t['id'])}</strong> "
            f"{html.escape(str(t['title']))} "
            f"(<em>{html.escape(str(t['owner']))}</em>) - "
            f"{'DONE' if t.get('done') else 'OPEN'}</li>"
            for t in tasks
        )
        list_html = f"<ul>{rows}</ul>" if rows else "<p>No tasks yet.</p>"
        return (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<title>NT548 Microservices Task Dashboard</title></head><body>"
            "<h1>NT548 Lab 2 - Microservices Task Dashboard</h1>"
            f"<p>Gateway: ok | Upstream task-service: {html.escape(upstream_status)}</p>"
            f"{list_html}"
            "</body></html>"
        )

    return app


app = create_app()
