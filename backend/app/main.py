import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .ai_service import summarize_event
from .config import get_settings
from .crud import (
    add_review_outcome,
    add_validation_note,
    build_dashboard_metrics,
    create_event,
    create_sop,
    get_event,
    list_events,
    list_sops,
    update_event,
    update_sop,
)
from .database import Base, SessionLocal, engine, get_db
from .models import SOPDocument
from .schemas import (
    AISummaryRequest,
    AISummaryResponse,
    DashboardResponse,
    EventCreate,
    EventRead,
    EventUpdate,
    ReviewOutcomeCreate,
    ReviewOutcomeRead,
    SOPCreate,
    SOPRead,
    SOPUpdate,
    ValidationNoteCreate,
    ValidationNoteRead,
)
from .seed_data import seed_defaults

settings = get_settings()
app = FastAPI(title=settings.app_name)

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Keep existing local databases forward-compatible when new operational fields are added.
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS source_type VARCHAR(80) DEFAULT 'fleet'"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS vendor_name VARCHAR(120) DEFAULT 'internal'"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS assignee_team VARCHAR(120) DEFAULT 'triage-ops'"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS evidence_links JSON DEFAULT '[]'::json"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS confidence_score DOUBLE PRECISION DEFAULT 0.0"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS policy_due_at TIMESTAMPTZ"))
        db.execute(text("ALTER TABLE driving_events ADD COLUMN IF NOT EXISTS resolved_at TIMESTAMPTZ"))
        db.commit()
        seed_defaults(db)
    finally:
        db.close()


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": settings.app_name, "env": settings.app_env}


@app.get("/api/events", response_model=list[EventRead])
def get_events(
    status: str | None = Query(default=None),
    owner: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_events(db, status=status, owner=owner, severity=severity)


@app.post("/api/events", response_model=EventRead)
def create_event_record(payload: EventCreate, db: Session = Depends(get_db)):
    return create_event(db, payload)


@app.patch("/api/events/{event_id}", response_model=EventRead)
def update_event_record(event_id: uuid.UUID, payload: EventUpdate, db: Session = Depends(get_db)):
    event = get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    try:
        return update_event(db, event, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/events/{event_id}/notes", response_model=ValidationNoteRead)
def add_event_note(event_id: uuid.UUID, payload: ValidationNoteCreate, db: Session = Depends(get_db)):
    event = get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return add_validation_note(db, event, payload)


@app.post("/api/events/{event_id}/reviews", response_model=ReviewOutcomeRead)
def add_event_review(event_id: uuid.UUID, payload: ReviewOutcomeCreate, db: Session = Depends(get_db)):
    event = get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return add_review_outcome(db, event, payload)


@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)):
    return build_dashboard_metrics(db)


@app.get("/api/sops", response_model=list[SOPRead])
def get_sops(db: Session = Depends(get_db)):
    return list_sops(db)


@app.post("/api/sops", response_model=SOPRead)
def create_sop_record(payload: SOPCreate, db: Session = Depends(get_db)):
    return create_sop(db, payload)


@app.patch("/api/sops/{sop_id}", response_model=SOPRead)
def update_sop_record(sop_id: uuid.UUID, payload: SOPUpdate, db: Session = Depends(get_db)):
    sop = db.scalar(select(SOPDocument).where(SOPDocument.id == sop_id))
    if not sop:
        raise HTTPException(status_code=404, detail="SOP not found")
    return update_sop(db, sop, payload)


@app.post("/api/ai/summarize", response_model=AISummaryResponse)
def ai_summarize(payload: AISummaryRequest, db: Session = Depends(get_db)):
    event = None
    if payload.event_id:
        event = get_event(db, payload.event_id)
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

    result = summarize_event(event, payload.free_text)
    return result


project_root = Path(__file__).resolve().parents[2]
react_build = project_root / "frontend" / "dist"

if react_build.exists():
    app.mount("/", StaticFiles(directory=str(react_build), html=True), name="frontend")
else:
    @app.get("/")
    def frontend_not_built():
        return {
            "message": "React build not found. Run frontend dev server on :5173 or build frontend/dist for FastAPI static hosting."
        }
