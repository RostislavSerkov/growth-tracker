from fastapi import APIRouter
from datetime import date, timedelta
from app.database import get_connection

router = APIRouter(prefix="/api/plan", tags=["planner"])


@router.post("/generate")
def generate_plan(template_id: int = None):
    """
    Генерирует план на сегодня:
    1. Переносит незавершённые задачи со вчера
    2. Добавляет задачи из шаблона (если указан)
    Пропускает дубликаты по названию.
    """
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    added = []

    with get_connection() as conn:
        existing_titles = {
            r["title"]
            for r in conn.execute(
                "SELECT title FROM tasks WHERE date = ?", (today,)
            ).fetchall()
        }

        # Перенос незавершённых задач со вчера
        unfinished = conn.execute(
            "SELECT * FROM tasks WHERE date = ? AND done = 0", (yesterday,)
        ).fetchall()
        for t in unfinished:
            if t["title"] not in existing_titles:
                conn.execute(
                    """INSERT INTO tasks (date, title, priority, time_slot, carried_over)
                       VALUES (?, ?, ?, ?, 1)""",
                    (today, t["title"], t["priority"], t["time_slot"]),
                )
                existing_titles.add(t["title"])
                added.append({"title": t["title"], "source": "carryover"})

        # Задачи из шаблона
        if template_id:
            template_tasks = conn.execute(
                "SELECT * FROM template_tasks WHERE template_id = ? ORDER BY priority, time_slot",
                (template_id,),
            ).fetchall()
            for tt in template_tasks:
                if tt["title"] not in existing_titles:
                    conn.execute(
                        """INSERT INTO tasks (date, title, priority, time_slot)
                           VALUES (?, ?, ?, ?)""",
                        (today, tt["title"], tt["priority"], tt["time_slot"]),
                    )
                    existing_titles.add(tt["title"])
                    added.append({"title": tt["title"], "source": "template"})

        # Итого задач на сегодня
        total = conn.execute(
            "SELECT COUNT(*) as cnt FROM tasks WHERE date = ?", (today,)
        ).fetchone()["cnt"]

    return {
        "date": today,
        "added": added,
        "total_tasks": total,
    }
