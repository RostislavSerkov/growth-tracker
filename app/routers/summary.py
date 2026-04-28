from fastapi import APIRouter
from datetime import date
from app.database import get_connection
from app.models import SummaryUpsert, SummaryOut

router = APIRouter(prefix="/api/summary", tags=["summary"])


def _day_status(conn, day: str) -> str:
    tasks = conn.execute(
        "SELECT done FROM tasks WHERE date = ?", (day,)
    ).fetchall()
    if not tasks:
        return "yellow"
    total = len(tasks)
    done = sum(1 for t in tasks if t["done"])
    pct = done / total
    if pct >= 0.75:
        return "green"
    if pct >= 0.4:
        return "yellow"
    return "red"


@router.get("/today", response_model=SummaryOut)
def get_today_summary():
    today = date.today().isoformat()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM day_summary WHERE date = ?", (today,)
        ).fetchone()
        status = _day_status(conn, today)
    if row:
        return SummaryOut(
            date=row["date"],
            done_text=row["done_text"],
            unclear_text=row["unclear_text"],
            tomorrow_text=row["tomorrow_text"],
            sleep_time=row["sleep_time"],
            day_status=status,
        )
    return SummaryOut(date=today, done_text=None, unclear_text=None,
                      tomorrow_text=None, sleep_time=None, day_status=status)


@router.post("/today", response_model=SummaryOut)
def save_summary(body: SummaryUpsert):
    today = date.today().isoformat()
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO day_summary (date, done_text, unclear_text, tomorrow_text, sleep_time, updated_at)
            VALUES (?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(date) DO UPDATE SET
                done_text = excluded.done_text,
                unclear_text = excluded.unclear_text,
                tomorrow_text = excluded.tomorrow_text,
                sleep_time = excluded.sleep_time,
                updated_at = excluded.updated_at
        """, (today, body.done_text, body.unclear_text, body.tomorrow_text, body.sleep_time))
        status = _day_status(conn, today)
    return SummaryOut(
        date=today,
        done_text=body.done_text,
        unclear_text=body.unclear_text,
        tomorrow_text=body.tomorrow_text,
        sleep_time=body.sleep_time,
        day_status=status,
    )
