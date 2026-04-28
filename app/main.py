from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import mood, tasks, habits, summary, templates, planner, roadmap

app = FastAPI(title="Mood & Tasks Tracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(mood.router)
app.include_router(tasks.router)
app.include_router(habits.router)
app.include_router(summary.router)
app.include_router(templates.router)
app.include_router(planner.router)
app.include_router(roadmap.router)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def index():
    return FileResponse("app/static/index.html")


@app.get("/roadmap")
def roadmap_page():
    return FileResponse("app/static/roadmap.html")
