from fastapi import APIRouter, HTTPException
from datetime import date
from typing import List
from app.database import get_connection
from app.models import TaskCreate, TaskOut

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _row_to_task(row) -> dict:
    return {
        "id": row["id"],
        "date": row["date"],
        "title": row["title"],
        "done": bool(row["done"]),
        "priority": row["priority"] if row["priority"] is not None else 2,
        "time_slot": row["time_slot"],
        "carried_over": bool(row["carried_over"]),
        "created_at": row["created_at"],
    }


@router.post("", response_model=TaskOut)
def create_task(body: TaskCreate):
    today = date.today().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (date, title, priority, time_slot) VALUES (?, ?, ?, ?)",
            (today, body.title, body.priority, body.time_slot),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_task(row)


@router.get("/today", response_model=List[TaskOut])
def get_today_tasks():
    today = date.today().isoformat()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE date = ? ORDER BY priority, time_slot, created_at",
            (today,),
        ).fetchall()
    return [_row_to_task(r) for r in rows]


@router.patch("/{task_id}", response_model=TaskOut)
def toggle_task(task_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Task not found")
        conn.execute(
            "UPDATE tasks SET done = ? WHERE id = ?", (0 if row["done"] else 1, task_id)
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _row_to_task(row)


@router.delete("/{task_id}")
def delete_task(task_id: int):
    with get_connection() as conn:
        if not conn.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Task not found")
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return {"ok": True}
