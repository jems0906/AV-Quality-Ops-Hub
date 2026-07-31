from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from .config import get_settings
from .models import DrivingEvent

settings = get_settings()


KEYWORD_CATEGORY_MAP = {
    "hard brake": "planning-instability",
    "near miss": "safety-critical",
    "lane": "perception-lane",
    "pedestrian": "vru-detection",
    "construction": "map-localization",
    "false": "false-positive",
}


def _fallback_summary(text: str) -> dict[str, Any]:
    normalized = text.lower()
    category = "general-quality"
    confidence = 0.58
    next_action = "Assign to triage lead for deeper labeling review"

    for keyword, mapped in KEYWORD_CATEGORY_MAP.items():
        if keyword in normalized:
            category = mapped
            confidence = 0.75
            break

    return {
        "summary": f"Event appears related to {category}. Preliminary signal extracted from event metadata and notes.",
        "suggested_category": category,
        "confidence": confidence,
        "recommended_next_action": next_action,
    }


def summarize_event(event: DrivingEvent | None, free_text: str | None) -> dict[str, Any]:
    event_blob = {
        "vehicle_id": event.vehicle_id if event else None,
        "scenario_type": event.scenario_type if event else None,
        "labels": event.labels if event else [],
        "severity": event.severity.value if event else None,
        "status": event.triage_status.value if event else None,
        "next_action": event.next_action if event else None,
        "notes": [n.note for n in event.validation_notes] if event else [],
        "free_text": free_text,
    }

    user_text = json.dumps(event_blob)

    if not settings.openai_api_key:
        return _fallback_summary(user_text)

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.responses.create(
            model=settings.openai_model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are an autonomous driving SW quality operations assistant. "
                        "Return strict JSON with keys: summary, suggested_category, confidence, recommended_next_action."
                    ),
                },
                {
                    "role": "user",
                    "content": user_text,
                },
            ],
        )
        output_text = response.output_text.strip()
        parsed = json.loads(output_text)
        return {
            "summary": parsed.get("summary", "No summary returned."),
            "suggested_category": parsed.get("suggested_category", "general-quality"),
            "confidence": float(parsed.get("confidence", 0.65)),
            "recommended_next_action": parsed.get("recommended_next_action", "Review with operations lead."),
        }
    except Exception:
        return _fallback_summary(user_text)
