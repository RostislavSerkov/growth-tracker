from fastapi import APIRouter, HTTPException
from datetime import date
from typing import Optional, List
from app.database import get_connection
from app.models import MoodCreate, MoodOut

router = APIRouter(prefix="/api/mood", tags=["mood"])


@router.post("", response_model=MoodOut)
def save_mood(body: MoodCreate):
    today = date.today().isoformat()
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM moods WHERE date = ?", (today,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE moods SET score = ?, comment = ? WHERE date = ?",
                (body.score, body.comment, today),
            )
        else:
            conn.execute(
                "INSERT INTO moods (date, score, comment) VALUES (?, ?, ?)",
                (today, body.score, body.comment),
            )
        row = conn.execute(
            "SELECT * FROM moods WHERE date = ?", (today,)
        ).fetchone()
    return dict(row)


@router.get("/today", response_model=Optional[MoodOut])
def get_today_mood():
    today = date.today().isoformat()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM moods WHERE date = ?", (today,)
        ).fetchone()
    return dict(row) if row else None


@router.get("/history")
def get_history(days: int = 30):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM moods ORDER BY date DESC LIMIT ?", (days,)
        ).fetchall()
    return [dict(r) for r in rows]
