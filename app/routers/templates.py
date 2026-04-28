from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_connection
from app.models import TemplateCreate, TemplateOut, TemplateTaskCreate, TemplateTaskOut

router = APIRouter(prefix="/api/templates", tags=["templates"])


def _load_template(conn, template_id: int) -> dict:
    t = conn.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
    if not t:
        return None
    tasks = conn.execute(
        "SELECT * FROM template_tasks WHERE template_id = ? ORDER BY time_slot, priority",
        (template_id,),
    ).fetchall()
    return TemplateOut(
        id=t["id"],
        name=t["name"],
        emoji=t["emoji"],
        tasks=[
            TemplateTaskOut(
                id=tt["id"],
                title=tt["title"],
                time_slot=tt["time_slot"],
                priority=tt["priority"] if tt["priority"] is not None else 2,
            )
            for tt in tasks
        ],
    )


@router.get("", response_model=List[TemplateOut])
def get_templates():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM templates ORDER BY created_at").fetchall()
        return [_load_template(conn, r["id"]) for r in rows]


@router.post("", response_model=TemplateOut)
def create_template(body: TemplateCreate):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO templates (name, emoji) VALUES (?, ?)", (body.name, body.emoji)
        )
        return _load_template(conn, cur.lastrowid)


@router.delete("/{template_id}")
def delete_template(template_id: int):
    with get_connection() as conn:
        if not conn.execute("SELECT id FROM templates WHERE id = ?", (template_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Template not found")
        conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))
    return {"ok": True}


@router.post("/{template_id}/tasks", response_model=TemplateTaskOut)
def add_template_task(template_id: int, body: TemplateTaskCreate):
    with get_connection() as conn:
        if not conn.execute("SELECT id FROM templates WHERE id = ?", (template_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Template not found")
        cur = conn.execute(
            "INSERT INTO template_tasks (template_id, title, time_slot, priority) VALUES (?, ?, ?, ?)",
            (template_id, body.title, body.time_slot, body.priority),
        )
        row = conn.execute("SELECT * FROM template_tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return TemplateTaskOut(
        id=row["id"],
        title=row["title"],
        time_slot=row["time_slot"],
        priority=row["priority"] if row["priority"] is not None else 2,
    )


@router.delete("/{template_id}/tasks/{task_id}")
def delete_template_task(template_id: int, task_id: int):
    with get_connection() as conn:
        if not conn.execute(
            "SELECT id FROM template_tasks WHERE id = ? AND template_id = ?",
            (task_id, template_id),
        ).fetchone():
            raise HTTPException(status_code=404, detail="Task not found")
        conn.execute("DELETE FROM template_tasks WHERE id = ?", (task_id,))
    return {"ok": True}
