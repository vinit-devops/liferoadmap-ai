from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import Conversation, IntakeData, Plan, User
from app.db.session import get_db_session
from app.state import plan_generator

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("/{conversation_id}")
async def get_plan(
    conversation_id: UUID,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    plan = await session.scalar(
        select(Plan)
        .join(Conversation, Conversation.id == Plan.conversation_id)
        .where(Plan.conversation_id == conversation_id, Conversation.user_id == user.id)
        .order_by(Plan.version.desc())
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"id": str(plan.id), "conversation_id": str(plan.conversation_id), "version": plan.version, "content": plan.content}


@router.post("/{conversation_id}/regenerate")
async def regenerate_plan(
    conversation_id: UUID,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    conversation = await session.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    intake_rows = (
        await session.scalars(select(IntakeData).where(IntakeData.conversation_id == conversation.id))
    ).all()
    intake_data = {row.chapter: row.data for row in intake_rows}
    latest_version = await session.scalar(
        select(Plan.version).where(Plan.conversation_id == conversation.id).order_by(Plan.version.desc())
    )
    next_version = (latest_version or 0) + 1
    plan = await plan_generator.generate_and_save(
        session=session,
        user_id=user.id,
        conversation_id=conversation.id,
        intake_data=intake_data,
        version=next_version,
    )
    return {"id": str(plan.id), "version": plan.version, "content": plan.content}
