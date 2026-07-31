import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from .models import DrivingEvent, ReviewOutcome, SOPDocument, SeverityLevel, TriageStatus, ValidationNote

ALLOWED_STATUS_TRANSITIONS = {
    TriageStatus.new: {TriageStatus.in_review, TriageStatus.blocked},
    TriageStatus.in_review: {TriageStatus.blocked, TriageStatus.resolved},
    TriageStatus.blocked: {TriageStatus.in_review, TriageStatus.resolved},
    TriageStatus.resolved: {TriageStatus.in_review},
}

from .schemas import (
    EventCreate,
    EventUpdate,
    ReviewOutcomeCreate,
    SOPCreate,
    SOPUpdate,
    ValidationNoteCreate,
)


def list_events(db: Session, status: str | None = None, owner: str | None = None, severity: str | None = None):
    query = select(DrivingEvent).options(
        joinedload(DrivingEvent.validation_notes),
        joinedload(DrivingEvent.review_outcomes),
    )
    if status:
        query = query.where(DrivingEvent.triage_status == status)
    if owner:
        query = query.where(DrivingEvent.owner == owner)
    if severity:
        query = query.where(DrivingEvent.severity == severity)
    query = query.order_by(DrivingEvent.event_time.desc())
    return db.scalars(query).unique().all()


def get_event(db: Session, event_id: uuid.UUID):
    query = (
        select(DrivingEvent)
        .where(DrivingEvent.id == event_id)
        .options(joinedload(DrivingEvent.validation_notes), joinedload(DrivingEvent.review_outcomes))
    )
    return db.scalars(query).unique().first()


def create_event(db: Session, payload: EventCreate):
    event = DrivingEvent(**payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def update_event(db: Session, event: DrivingEvent, payload: EventUpdate):
    updates = payload.model_dump(exclude_none=True)
    next_status = updates.get("triage_status")
    if next_status and next_status != event.triage_status:
        allowed = ALLOWED_STATUS_TRANSITIONS.get(event.triage_status, set())
        if next_status not in allowed:
            raise ValueError(f"Invalid triage status transition: {event.triage_status.value} -> {next_status.value}")

    if next_status == TriageStatus.resolved:
        updates["resolved_at"] = datetime.now(timezone.utc)
    elif next_status and event.triage_status == TriageStatus.resolved and next_status != TriageStatus.resolved:
        updates["resolved_at"] = None

    for key, value in updates.items():
        setattr(event, key, value)
    event.updated_at = datetime.utcnow()
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def add_validation_note(db: Session, event: DrivingEvent, payload: ValidationNoteCreate):
    note = ValidationNote(event_id=event.id, **payload.model_dump())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def add_review_outcome(db: Session, event: DrivingEvent, payload: ReviewOutcomeCreate):
    outcome = ReviewOutcome(event_id=event.id, **payload.model_dump())
    db.add(outcome)
    db.commit()
    db.refresh(outcome)
    return outcome


def list_sops(db: Session):
    return db.scalars(select(SOPDocument).order_by(SOPDocument.updated_at.desc())).all()


def create_sop(db: Session, payload: SOPCreate):
    sop = SOPDocument(**payload.model_dump())
    db.add(sop)
    db.commit()
    db.refresh(sop)
    return sop


def update_sop(db: Session, sop: SOPDocument, payload: SOPUpdate):
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(sop, key, value)
    sop.updated_at = datetime.utcnow()
    db.add(sop)
    db.commit()
    db.refresh(sop)
    return sop


def build_dashboard_metrics(db: Session):
    events = db.scalars(select(DrivingEvent)).all()
    if not events:
        return {
            "total_events": 0,
            "open_issues": 0,
            "critical_open_issues": 0,
            "sla_breached_open_issues": 0,
            "false_positive_rate": 0.0,
            "avg_turnaround_hours": 0.0,
            "issue_trends": [],
            "coverage_by_scenario": [],
            "status_breakdown": [],
        }

    def _as_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    total = len(events)
    open_issues = sum(1 for e in events if e.triage_status != TriageStatus.resolved)
    critical_open_issues = sum(
        1 for e in events if e.triage_status != TriageStatus.resolved and e.severity == SeverityLevel.critical
    )
    now = datetime.now(timezone.utc)
    sla_breached_open_issues = sum(
        1
        for e in events
        if e.triage_status != TriageStatus.resolved and e.policy_due_at and _as_utc(e.policy_due_at) < now
    )
    false_positives = sum(1 for e in events if e.is_false_positive)
    avg_turnaround = round(sum(e.turnaround_hours for e in events) / total, 2)

    trend_counter = defaultdict(Counter)
    scenario_counter = Counter()
    status_counter = Counter()

    for event in events:
        day = event.event_time.strftime("%Y-%m-%d")
        trend_counter[day][event.severity.value] += 1
        scenario_counter[event.scenario_type] += 1
        status_counter[event.triage_status.value] += 1

    issue_trends = []
    for day in sorted(trend_counter.keys()):
        point = {"day": day}
        point.update(trend_counter[day])
        issue_trends.append(point)

    coverage_by_scenario = [{"scenario": key, "count": value} for key, value in scenario_counter.items()]
    status_breakdown = [{"status": key, "count": value} for key, value in status_counter.items()]

    return {
        "total_events": total,
        "open_issues": open_issues,
        "critical_open_issues": critical_open_issues,
        "sla_breached_open_issues": sla_breached_open_issues,
        "false_positive_rate": round((false_positives / total) * 100, 2),
        "avg_turnaround_hours": avg_turnaround,
        "issue_trends": issue_trends,
        "coverage_by_scenario": coverage_by_scenario,
        "status_breakdown": status_breakdown,
    }
