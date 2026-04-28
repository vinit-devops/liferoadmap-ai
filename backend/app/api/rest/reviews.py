from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import Conversation, Plan, PlanReview, User
from app.db.session import get_db_session
from app.services.plan.prompts import PLAN_SYSTEM_PROMPT
from app.state import llm_service

router = APIRouter(prefix="/reviews", tags=["reviews"])

REASSESSMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "contradictions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "contradictions"],
}


@router.post("/{plan_id}")
async def create_monthly_review(
    plan_id: UUID,
    checkin_payload: dict,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    plan = await session.scalar(
        select(Plan).join(Conversation, Conversation.id == Plan.conversation_id).where(
            Plan.id == plan_id, Conversation.user_id == user.id
        )
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")

    review_payload = await llm_service.generate_response(
        system_prompt=PLAN_SYSTEM_PROMPT,
        user_input={"plan": plan.content, "monthly_checkin": checkin_payload},
        json_schema=REASSESSMENT_SCHEMA,
    )
    review = PlanReview(
        plan_id=plan.id,
        month=date.today().replace(day=1),
        summary=review_payload["summary"],
        contradictions={"items": review_payload["contradictions"]},
    )
    session.add(review)
    await session.commit()
    await session.refresh(review)
    return {"id": str(review.id), "summary": review.summary, "contradictions": review.contradictions}
