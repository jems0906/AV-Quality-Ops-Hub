import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, Float, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class SeverityLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class TriageStatus(str, Enum):
    new = "new"
    in_review = "in_review"
    blocked = "blocked"
    resolved = "resolved"


class ReviewDecision(str, Enum):
    approved = "approved"
    rejected = "rejected"
    needs_followup = "needs_followup"


class ValidationOutcome(str, Enum):
    pass_check = "pass"
    fail_check = "fail"
    investigate = "investigate"


class DrivingEvent(Base):
    __tablename__ = "driving_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    vehicle_id: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[str] = mapped_column(String(200), default="unknown")
    scenario_type: Mapped[str] = mapped_column(String(120), nullable=False)
    issue_category: Mapped[str] = mapped_column(String(120), default="unclassified")
    source_type: Mapped[str] = mapped_column(String(80), default="fleet")
    vendor_name: Mapped[str] = mapped_column(String(120), default="internal")
    assignee_team: Mapped[str] = mapped_column(String(120), default="triage-ops")
    labels: Mapped[list[str]] = mapped_column(JSON, default=list)
    evidence_links: Mapped[list[str]] = mapped_column(JSON, default=list)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[SeverityLevel] = mapped_column(SqlEnum(SeverityLevel), default=SeverityLevel.medium, nullable=False)
    triage_status: Mapped[TriageStatus] = mapped_column(SqlEnum(TriageStatus), default=TriageStatus.new, nullable=False)
    owner: Mapped[str] = mapped_column(String(120), default="unassigned")
    next_action: Mapped[str] = mapped_column(String(240), default="assign owner")
    dataset_segment: Mapped[str] = mapped_column(String(120), default="unknown")
    policy_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, default=False)
    turnaround_hours: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    validation_notes: Mapped[list["ValidationNote"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    review_outcomes: Mapped[list["ReviewOutcome"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class ValidationNote(Base):
    __tablename__ = "validation_notes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("driving_events.id", ondelete="CASCADE"))
    author: Mapped[str] = mapped_column(String(120), default="qa-analyst")
    note: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[ValidationOutcome] = mapped_column(SqlEnum(ValidationOutcome), default=ValidationOutcome.investigate)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    event: Mapped[DrivingEvent] = relationship(back_populates="validation_notes")


class ReviewOutcome(Base):
    __tablename__ = "review_outcomes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("driving_events.id", ondelete="CASCADE"))
    reviewer: Mapped[str] = mapped_column(String(120), default="swqops-reviewer")
    decision: Mapped[ReviewDecision] = mapped_column(SqlEnum(ReviewDecision), default=ReviewDecision.needs_followup)
    comments: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    event: Mapped[DrivingEvent] = relationship(back_populates="review_outcomes")


class SOPDocument(Base):
    __tablename__ = "sop_documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[str] = mapped_column(String(30), default="v1.0")
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str] = mapped_column(String(120), default="quality-team")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
