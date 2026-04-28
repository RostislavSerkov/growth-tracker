from fastapi import APIRouter, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from app.database import get_connection

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])

PHASE_META = {
    1: {"title": "Linux + Bash + Сети",        "subtitle": "Фундамент без которого остальное не строится.",                                   "weeks": "Нед. 1–8",   "duration": "8 недель"},
    2: {"title": "SQL + PostgreSQL",            "subtitle": "То, что нужно каждому DevOps-инженеру. Базы — не «чужая работа».",               "weeks": "Нед. 9–20",  "duration": "12 недель"},
    3: {"title": "Docker + CI/CD",              "subtitle": "Здесь начинается настоящий DevOps. Контейнеризация — стандарт индустрии.",       "weeks": "Нед. 21–28", "duration": "8 недель"},
    4: {"title": "Kubernetes + Monitoring",     "subtitle": "Индустриальный стандарт оркестрации. Prometheus и Grafana в боевых условиях.",   "weeks": "Нед. 29–40", "duration": "12 недель"},
    5: {"title": "Python + Cloud + Карьера",   "subtitle": "То, что делает тебя нанимаемым.",                                                "weeks": "Нед. 41–52", "duration": "12 недель"},
}


class TopicUpdate(BaseModel):
    status: Optional[str] = None   # done / current / upcoming
    note: Optional[str] = None


class EventCreate(BaseModel):
    topic_id: Optional[int] = None
    event_type: str
    description: str


def _phase_status(topics: list) -> str:
    statuses = [t["status"] for t in topics]
    if all(s == "done" for s in statuses):
        return "done"
    if any(s == "current" for s in statuses):
        return "current"
    return "upcoming"


@router.get("")
def get_roadmap():
    with get_connection() as conn:
        topics = conn.execute(
            "SELECT * FROM roadmap_topics ORDER BY phase, sort_order"
        ).fetchall()

    phases = []
    for phase_num in range(1, 6):
        phase_topics = [dict(t) for t in topics if t["phase"] == phase_num]
        meta = PHASE_META[phase_num]
        phases.append({
            "phase": phase_num,
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "weeks": meta["weeks"],
            "duration": meta["duration"],
            "status": _phase_status(phase_topics),
            "topics": phase_topics,
        })

    current_phase = next((p["phase"] for p in phases if p["status"] == "current"), 1)
    current_topic = next(
        (t for p in phases for t in p["topics"] if t["status"] == "current"), None
    )

    return {
        "phases": phases,
        "current_phase": current_phase,
        "current_topic": current_topic,
    }


@router.patch("/topics/{topic_id}")
def update_topic(topic_id: int, body: TopicUpdate):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM roadmap_topics WHERE id = ?", (topic_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Topic not found")

        if body.status == "current":
            # Снимаем current со всех остальных тем
            conn.execute(
                "UPDATE roadmap_topics SET status = 'upcoming' WHERE status = 'current' AND id != ?",
                (topic_id,),
            )

        old_status = row["status"]
        updates, values = [], []
        if body.status is not None:
            updates.append("status = ?"); values.append(body.status)
        if body.note is not None:
            updates.append("note = ?"); values.append(body.note)

        if updates:
            values.append(topic_id)
            conn.execute(
                f"UPDATE roadmap_topics SET {', '.join(updates)} WHERE id = ?", values
            )

        # Автологирование события при смене статуса
        if body.status and body.status != old_status:
            status_labels = {"done": "завершена", "current": "начата", "upcoming": "отложена"}
            desc = f"Тема «{row['title']}» {status_labels.get(body.status, body.status)}"
            conn.execute(
                "INSERT INTO roadmap_events (topic_id, event_type, description) VALUES (?, ?, ?)",
                (topic_id, body.status, desc),
            )

        updated = conn.execute(
            "SELECT * FROM roadmap_topics WHERE id = ?", (topic_id,)
        ).fetchone()

    return dict(updated)


@router.post("/events")
def log_event(body: EventCreate):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO roadmap_events (topic_id, event_type, description) VALUES (?, ?, ?)",
            (body.topic_id, body.event_type, body.description),
        )
        row = conn.execute(
            "SELECT * FROM roadmap_events WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


@router.get("/events")
def get_events(limit: int = 20):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT e.*, t.title as topic_title
               FROM roadmap_events e
               LEFT JOIN roadmap_topics t ON e.topic_id = t.id
               ORDER BY e.created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
