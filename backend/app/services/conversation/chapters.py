from dataclasses import dataclass


@dataclass(frozen=True)
class Chapter:
    key: str
    objective: str
    extraction_schema: dict


CHAPTERS: list[Chapter] = [
    Chapter(
        key="identity_context",
        objective="Understand user's current life stage, responsibilities, and baseline routine.",
        extraction_schema={
            "type": "object",
            "properties": {
                "age_range": {"type": "string"},
                "location": {"type": "string"},
                "education_level": {"type": "string"},
                "current_role": {"type": "string"},
                "available_hours_weekly": {"type": "number"},
            },
            "required": ["current_role", "available_hours_weekly"],
        },
    ),
    Chapter(
        key="goals",
        objective="Capture concrete 12-24 month career/life goals with measurable targets.",
        extraction_schema={
            "type": "object",
            "properties": {
                "primary_goal": {"type": "string"},
                "timeline_months": {"type": "integer"},
                "success_metric": {"type": "string"},
            },
            "required": ["primary_goal", "timeline_months", "success_metric"],
        },
    ),
    Chapter(
        key="constraints",
        objective="Identify hard constraints, risks, debt, health, and dependency blockers.",
        extraction_schema={
            "type": "object",
            "properties": {
                "financial_limitations": {"type": "string"},
                "time_constraints": {"type": "string"},
                "health_or_family_constraints": {"type": "string"},
                "risk_tolerance": {"type": "string"},
            },
            "required": ["time_constraints", "risk_tolerance"],
        },
    ),
    Chapter(
        key="preferences",
        objective="Collect preferred learning style, work style, and acceptable trade-offs.",
        extraction_schema={
            "type": "object",
            "properties": {
                "learning_style": {"type": "string"},
                "preferred_work_mode": {"type": "string"},
                "non_negotiables": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["learning_style", "preferred_work_mode"],
        },
    ),
]
