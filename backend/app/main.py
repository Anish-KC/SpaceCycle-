from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from backend.app.database import Base, engine
from backend.app import models  # noqa: F401
from backend.app.routers import assessments, ledger, objects

# Ensure tables exist on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SpaceCycle API",
    description="AI-assisted orbital debris material assessment & circular resource planner",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(objects.router)
app.include_router(assessments.router)
app.include_router(ledger.router)

FRONTEND_FILE = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "SpaceCycle API"}


@app.get("/")
def serve_frontend():
    if FRONTEND_FILE.exists() and FRONTEND_FILE.stat().st_size > 0:
        return FileResponse(FRONTEND_FILE)
    return {
        "message": "SpaceCycle API is running. Visit /docs for Swagger UI.",
    }