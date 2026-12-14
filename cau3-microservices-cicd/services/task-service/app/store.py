import sqlite3
from pathlib import Path
from typing import Any


class TaskStore:
    """SQLite-backed task repository for the backend microservice."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def ping(self) -> bool:
        with self._connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return True

    def list_tasks(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, title, owner, done FROM tasks ORDER BY id ASC"
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def create_task(self, title: str, owner: str) -> dict[str, Any]:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (title, owner, done) VALUES (?, ?, 0)",
                (title, owner),
            )
            conn.commit()
            task_id = cursor.lastrowid
            row = conn.execute(
                "SELECT id, title, owner, done FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return self._row_to_dict(row)

    def update_task(self, task_id: int, done: bool) -> dict[str, Any] | None:
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE tasks SET done = ? WHERE id = ?",
                (1 if done else 0, task_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT id, title, owner, done FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return self._row_to_dict(row)

    def delete_task(self, task_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": int(row["id"]),
            "title": str(row["title"]),
            "owner": str(row["owner"]),
            "done": bool(row["done"]),
        }
