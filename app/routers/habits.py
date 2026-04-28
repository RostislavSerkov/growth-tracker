from fastapi import APIRouter, HTTPException
from datetime import date, timedelta
from typing import List
from app.database import get_connection
from app.models import HabitCreate, HabitOut

router = APIRouter(prefix="/api/habits", tags=["habits"])


def _calc_streak(conn, habit_id: int) -> int:
    rows = conn.execute(
        "SELECT date FROM habit_logs WHERE habit_id = ? AND done = 1 ORDER BY date DESC",
        (habit_id,),
    ).fetchall()
    if not rows:
        return 0
    streak = 0
    check = date.today()
    for row in rows:
        if row["date"] == check.isoformat():
            streak += 1
            check -= timedelta(days=1)
        elif row["date"] == (check - timedelta(days=1)).isoformat():
            # вчерашний день ещё считается (день ещё не закончился)
            check = date.fromisoformat(row["date"]) - timedelta(days=1)
            streak += 1
        else:
            break
    return streak


@router.get("", response_model=List[HabitOut])
def get_habits():
    today = date.today().isoformat()
    with get_connection() as conn:
        habits = conn.execute("SELECT * FROM habits ORDER BY created_at").fetchall()
        result = []
        for h in habits:
            log = conn.execute(
                "SELECT done FROM habit_logs WHERE habit_id = ? AND date = ?",
                (h["id"], today),
            ).fetchone()
            streak = _calc_streak(conn, h["id"])
            result.append(HabitOut(
                id=h["id"],
                title=h["title"],
                emoji=h["emoji"],
                done_today=bool(log and log["done"]),
                streak=streak,
            ))
    return result


@router.post("", response_model=HabitOut)
def create_habit(body: HabitCreate):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO habits (title, emoji) VALUES (?, ?)",
            (body.title, body.emoji),
        )
        habit = conn.execute(
            "SELECT * FROM habits WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return HabitOut(id=habit["id"], title=habit["title"], emoji=habit["emoji"])


@router.delete("/{habit_id}")
def delete_habit(habit_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM habits WHERE id = ?", (habit_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Habit not found")
        conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    return {"ok": True}


@router.patch("/{habit_id}/toggle", response_model=HabitOut)
def toggle_habit(habit_id: int):
    today = date.today().isoformat()
    with get_connection() as conn:
        habit = conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")
        log = conn.execute(
            "SELECT done FROM habit_logs WHERE habit_id = ? AND date = ?",
            (habit_id, today),
        ).fetchone()
        if log:
            new_done = 0 if log["done"] else 1
            conn.execute(
                "UPDATE habit_logs SET done = ? WHERE habit_id = ? AND date = ?",
                (new_done, habit_id, today),
            )
        else:
            conn.execute(
                "INSERT INTO habit_logs (habit_id, date, done) VALUES (?, ?, 1)",
                (habit_id, today),
            )
        streak = _calc_streak(conn, habit_id)
        log_after = conn.execute(
            "SELECT done FROM habit_logs WHERE habit_id = ? AND date = ?",
            (habit_id, today),
        ).fetchone()
    return HabitOut(
        id=habit["id"],
        title=habit["title"],
        emoji=habit["emoji"],
        done_today=bool(log_after and log_after["done"]),
        streak=streak,
    )
