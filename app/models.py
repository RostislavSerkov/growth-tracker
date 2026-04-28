from pydantic import BaseModel, Field
from typing import Optional, List


class MoodCreate(BaseModel):
    score: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


class MoodOut(BaseModel):
    id: int
    date: str
    score: int
    comment: Optional[str]
    created_at: str


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1)
    priority: Optional[int] = Field(2, ge=1, le=3)
    time_slot: Optional[str] = None


class TaskOut(BaseModel):
    id: int
    date: str
    title: str
    done: bool
    priority: int
    time_slot: Optional[str]
    carried_over: bool
    created_at: str


class TemplateTaskCreate(BaseModel):
    title: str = Field(..., min_length=1)
    time_slot: Optional[str] = None
    priority: Optional[int] = Field(2, ge=1, le=3)


class TemplateTaskOut(BaseModel):
    id: int
    title: str
    time_slot: Optional[str]
    priority: int


class TemplateCreate(BaseModel):
    name: str = Field(..., min_length=1)
    emoji: Optional[str] = "📋"


class TemplateOut(BaseModel):
    id: int
    name: str
    emoji: str
    tasks: List[TemplateTaskOut] = []


class HabitCreate(BaseModel):
    title: str = Field(..., min_length=1)
    emoji: Optional[str] = "✓"


class HabitOut(BaseModel):
    id: int
    title: str
    emoji: str
    done_today: bool = False
    streak: int = 0


class SummaryUpsert(BaseModel):
    done_text: Optional[str] = None
    unclear_text: Optional[str] = None
    tomorrow_text: Optional[str] = None
    sleep_time: Optional[str] = None


class SummaryOut(BaseModel):
    date: str
    done_text: Optional[str]
    unclear_text: Optional[str]
    tomorrow_text: Optional[str]
    sleep_time: Optional[str]
    day_status: str  # green / yellow / red
