from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import Conversation, ConversationStatus, ConversationTurn, IntakeData, TurnRole, User
from app.db.session import get_db_session
from app.schemas.common import TurnCreate
from app.state import conversation_runtime, metrics_emitter, plan_generator, tts_service

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("")
async def create_conversation(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    conversation = Conversation(user_id=user.id, status=ConversationStatus.active)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)

    state = conversation_runtime.store.get(conversation.id)
    first_question = await conversation_runtime.controller.next_question(state)
    audio_url, _ = await tts_service.synthesize_sentence(first_question)

    turn = ConversationTurn(
        conversation_id=conversation.id,
        role=TurnRole.assistant,
        text=first_question,
        audio_url=audio_url,
        latency_ms={},
    )
    session.add(turn)
    await session.commit()

    return {"id": str(conversation.id), "status": conversation.status.value, "first_question": first_question, "audio_url": audio_url}


@router.get("")
async def list_conversations(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict]:
    rows = (
        await session.scalars(
            select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.started_at.desc())
        )
    ).all()
    return [
        {
            "id": str(c.id),
            "status": c.status.value,
            "started_at": c.started_at,
            "completed_at": c.completed_at,
        }
        for c in rows
    ]


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    conversation = await session.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    turns = (
        await session.scalars(
            select(ConversationTurn)
            .where(ConversationTurn.conversation_id == conversation.id)
            .order_by(ConversationTurn.created_at.asc())
        )
    ).all()
    return {
        "id": str(conversation.id),
        "status": conversation.status.value,
        "turns": [
            {
                "id": str(t.id),
                "role": t.role.value,
                "text": t.text,
                "audio_url": t.audio_url,
                "latency_ms": t.latency_ms,
                "created_at": t.created_at,
            }
            for t in turns
        ],
    }


@router.post("/{conversation_id}/turns")
async def text_turn(
    conversation_id: UUID,
    payload: TurnCreate,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    conversation = await session.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    user_turn = ConversationTurn(
        conversation_id=conversation.id,
        role=TurnRole.user,
        text=payload.text,
        audio_url=None,
        latency_ms={},
    )
    session.add(user_turn)

    state = conversation_runtime.store.get(conversation.id)
    process_result = await conversation_runtime.controller.process_user_input(state, payload.text)
    chapter = process_result.get("chapter")
    if chapter:
        chapter_row = await session.scalar(
            select(IntakeData).where(IntakeData.conversation_id == conversation.id, IntakeData.chapter == chapter)
        )
        chapter_data = state.extracted.get(chapter, {})
        if chapter_row is None:
            chapter_row = IntakeData(
                conversation_id=conversation.id,
                chapter=chapter,
                data=chapter_data,
                completed_at=datetime.now(timezone.utc),
            )
            session.add(chapter_row)
        else:
            chapter_row.data = chapter_data
            chapter_row.completed_at = datetime.now(timezone.utc)

    reply_text = (
        "Thanks. Intake complete. I am generating your roadmap now."
        if process_result["completed"]
        else await conversation_runtime.controller.next_question(state)
    )
    audio_url, _ = await tts_service.synthesize_sentence(reply_text)
    assistant_turn = ConversationTurn(
        conversation_id=conversation.id,
        role=TurnRole.assistant,
        text=reply_text,
        audio_url=audio_url,
        latency_ms={},
    )
    session.add(assistant_turn)
    if process_result["completed"]:
        conversation.status = ConversationStatus.complete
        conversation.completed_at = datetime.now(timezone.utc)
        plan = await plan_generator.generate_and_save(
            session=session,
            user_id=user.id,
            conversation_id=conversation.id,
            intake_data=state.extracted,
        )
        reply_text = f"{reply_text} Plan generated."
        assistant_turn.text = reply_text
        assistant_turn.latency_ms = {"plan_id": str(plan.id)}
    await session.commit()
    metrics_emitter.put_count("text_fallback_turn")
    return {"text": reply_text, "audio_url": audio_url, "completed": process_result["completed"]}
