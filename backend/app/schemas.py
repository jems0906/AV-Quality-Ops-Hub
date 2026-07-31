import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .models import ReviewDecision, SeverityLevel, TriageStatus, ValidationOutcome


class ValidationNoteCreate(BaseModel):
    author: str = "qa-analyst"
    note: str
    outcome: ValidationOutcome = ValidationOutcome.investigate


class ValidationNoteRead(ValidationNoteCreate):
    id: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewOutcomeCreate(BaseModel):
    reviewer: str = "swqops-reviewer"
    decision: ReviewDecision = ReviewDecision.needs_followup
    comments: str = ""


class ReviewOutcomeRead(ReviewOutcomeCreate):
    id: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class EventBase(BaseModel):
    vehicle_id: str
    location: str = "unknown"
    scenario_type: str
    issue_category: str = "unclassified"
    source_type: str = "fleet"
    vendor_name: str = "internal"
    assignee_team: str = "triage-ops"
    labels: list[str] = Field(default_factory=list)
    evidence_links: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0
    severity: SeverityLevel = SeverityLevel.medium
    triage_status: TriageStatus = TriageStatus.new
    owner: str = "unassigned"
    next_action: str = "assign owner"
    dataset_segment: str = "unknown"
    policy_due_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    is_false_positive: bool = False
    turnaround_hours: float = 0.0


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    issue_category: Optional[str] = None
    source_type: Optional[str] = None
    vendor_name: Optional[str] = None
    assignee_team: Optional[str] = None
    confidence_score: Optional[float] = None
    evidence_links: Optional[list[str]] = None
    severity: Optional[SeverityLevel] = None
    triage_status: Optional[TriageStatus] = None
    owner: Optional[str] = None
    next_action: Optional[str] = None
    policy_due_at: Optional[datetime] = None
    is_false_positive: Optional[bool] = None
    turnaround_hours: Optional[float] = None


class EventRead(EventBase):
    id: uuid.UUID
    event_time: datetime
    created_at: datetime
    updated_at: datetime
    validation_notes: list[ValidationNoteRead] = Field(default_factory=list)
    review_outcomes: list[ReviewOutcomeRead] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class SOPBase(BaseModel):
    title: str
    version: str = "v1.0"
    tags: list[str] = Field(default_factory=list)
    content: str
    owner: str = "quality-team"
    active: bool = True


class SOPCreate(SOPBase):
    pass


class SOPUpdate(BaseModel):
    title: Optional[str] = None
    version: Optional[str] = None
    tags: Optional[list[str]] = None
    content: Optional[str] = None
    owner: Optional[str] = None
    active: Optional[bool] = None


class SOPRead(SOPBase):
    id: uuid.UUID
    updated_at: datetime

    model_config = {"from_attributes": True}


class DashboardResponse(BaseModel):
    total_events: int
    open_issues: int
    critical_open_issues: int
    sla_breached_open_issues: int
    false_positive_rate: float
    avg_turnaround_hours: float
    issue_trends: list[dict]
    coverage_by_scenario: list[dict]
    status_breakdown: list[dict]


class AISummaryRequest(BaseModel):
    event_id: Optional[uuid.UUID] = None
    free_text: Optional[str] = None


class AISummaryResponse(BaseModel):
    summary: str
    suggested_category: str
    confidence: float
    recommended_next_action: str
