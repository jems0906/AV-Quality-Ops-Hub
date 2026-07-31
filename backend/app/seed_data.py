from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import DrivingEvent, SOPDocument


def seed_defaults(db: Session):
    now = datetime.now(timezone.utc)
    has_events = db.scalar(select(DrivingEvent.id).limit(1))
    if not has_events:
        db.add_all(
            [
                DrivingEvent(
                    vehicle_id="AV-2041",
                    location="San Francisco - Mission",
                    scenario_type="unprotected_left_turn",
                    issue_category="planning-instability",
                    source_type="fleet",
                    vendor_name="internal",
                    assignee_team="planning-triage",
                    labels=["hard brake", "route jitter"],
                    evidence_links=["https://example.com/evidence/av-2041-left-turn"],
                    confidence_score=0.82,
                    severity="high",
                    triage_status="in_review",
                    owner="alex.chen",
                    next_action="Replay scenario and compare planner traces",
                    dataset_segment="urban_dense",
                    policy_due_at=now + timedelta(hours=6),
                    is_false_positive=False,
                    turnaround_hours=10.5,
                ),
                DrivingEvent(
                    vehicle_id="AV-1988",
                    location="Phoenix - Downtown",
                    scenario_type="pedestrian_crossing",
                    issue_category="vru-detection",
                    source_type="vendor_batch",
                    vendor_name="AnnotateCo",
                    assignee_team="perception-triage",
                    labels=["pedestrian", "occlusion"],
                    evidence_links=["https://example.com/evidence/av-1988-ped-cross"],
                    confidence_score=0.91,
                    severity="critical",
                    triage_status="blocked",
                    owner="maria.gomez",
                    next_action="Request additional lidar clip from vendor",
                    dataset_segment="night_ops",
                    policy_due_at=now - timedelta(hours=2),
                    is_false_positive=False,
                    turnaround_hours=21.0,
                ),
                DrivingEvent(
                    vehicle_id="AV-2103",
                    location="Los Angeles - Culver",
                    scenario_type="construction_zone",
                    issue_category="false-positive",
                    source_type="fleet",
                    vendor_name="internal",
                    assignee_team="map-quality",
                    labels=["construction", "cone", "false alarm"],
                    evidence_links=["https://example.com/evidence/av-2103-construction"],
                    confidence_score=0.76,
                    severity="medium",
                    triage_status="resolved",
                    owner="jamie.kim",
                    next_action="Close as expected behavior after map patch",
                    dataset_segment="construction",
                    resolved_at=now - timedelta(hours=5),
                    is_false_positive=True,
                    turnaround_hours=5.0,
                ),
            ]
        )

    has_sops = db.scalar(select(SOPDocument.id).limit(1))
    if not has_sops:
        db.add_all(
            [
                SOPDocument(
                    title="Critical Event Triage SOP",
                    version="v2.3",
                    tags=["triage", "critical", "safety"],
                    owner="swqops-core",
                    content=(
                        "1) Confirm clip integrity and sensor sync.\\n"
                        "2) Assign severity based on potential safety impact.\\n"
                        "3) Route to planner/perception owner within 30 minutes.\\n"
                        "4) Record final disposition and lessons learned."
                    ),
                ),
                SOPDocument(
                    title="Dataset QA Coverage Review",
                    version="v1.8",
                    tags=["dataset", "coverage", "vendor"],
                    owner="data-quality",
                    content=(
                        "1) Validate scenario diversity by city, weather, and time of day.\\n"
                        "2) Audit label consistency against golden set.\\n"
                        "3) Flag underrepresented edge cases and open follow-up action."
                    ),
                ),
            ]
        )

    db.commit()
