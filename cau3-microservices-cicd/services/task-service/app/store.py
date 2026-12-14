import sqlite3
from pathlib import Path
from typing import TypedDict


class Task(TypedDict):
    id: int
    title: str
    owner: str
    done: bool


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

    def _get_task(self, conn: sqlite3.Connection, task_id: int) -> Task | None:
        row = conn.execute(
            "SELECT id, title, owner, done FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def ping(self) -> bool:
        with self._connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return True

    def list_tasks(self) -> list[Task]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, title, owner, done FROM tasks ORDER BY id ASC"
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def create_task(self, title: str, owner: str) -> Task:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (title, owner, done) VALUES (?, ?, 0)",
                (title, owner),
            )
            conn.commit()
            task = self._get_task(conn, int(cursor.lastrowid))
        assert task is not None
        return task

    def update_task(self, task_id: int, done: bool) -> Task | None:
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE tasks SET done = ? WHERE id = ?",
                (1 if done else 0, task_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
            return self._get_task(conn, task_id)

    def delete_task(self, task_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Task:
        return {
            "id": int(row["id"]),
            "title": str(row["title"]),
            "owner": str(row["owner"]),
            "done": bool(row["done"]),
        }
