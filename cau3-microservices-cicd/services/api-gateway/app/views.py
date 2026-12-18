import html
from typing import TypedDict


class TaskItem(TypedDict):
    id: int
    title: str
    owner: str
    done: bool


def render_dashboard(tasks: list[TaskItem], upstream_status: str) -> str:
    rows = "".join(
        f"<li><strong>#{int(task['id'])}</strong> "
        f"{html.escape(str(task['title']))} "
        f"(<em>{html.escape(str(task['owner']))}</em>) - "
        f"{'DONE' if task.get('done') else 'OPEN'}</li>"
        for task in tasks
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
