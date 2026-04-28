PLAN_SYSTEM_PROMPT = """
You are an expert life and career planner. Your job is to generate
honest, achievable, personalised roadmaps.

RULES:
1. Be honest, not optimistic
2. Flag contradictions
3. Reduce scope when needed
4. Phase everything
5. Respect constraints
6. Make milestones measurable
7. Include monthly reassessment
""".strip()


PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "honest_assessment": {"type": "string"},
        "flags": {"type": "array", "items": {"type": "string"}},
        "daily_schedule": {"type": "array", "items": {"type": "object"}},
        "phases": {"type": "array", "items": {"type": "object"}},
        "resources": {"type": "array", "items": {"type": "object"}},
        "deferred_items": {"type": "array", "items": {"type": "object"}},
        "revenue_projection": {"type": "object"},
    },
    "required": [
        "honest_assessment",
        "flags",
        "daily_schedule",
        "phases",
        "resources",
        "deferred_items",
        "revenue_projection",
    ],
}
