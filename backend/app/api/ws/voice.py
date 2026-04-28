import asyncio
import base64
import json
import time
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.db.models import Conversation, ConversationStatus, ConversationTurn, IntakeData, TurnRole, User
from app.db.session import AsyncSessionLocal
from app.services.auth.firebase import verify_id_token
from app.state import conversation_runtime, metrics_emitter, plan_generator, stt_service, tts_service

router = APIRouter(tags=["voice"])


def _split_sentences(buffer: str) -> tuple[list[str], str]:
    sentences: list[str] = []
    current = []
    for char in buffer:
        current.append(char)
        if char in ".?!":
            sentence = "".join(current).strip()
            if sentence:
                sentences.append(sentence)
            current = []
    return sentences, "".join(current)


@router.websocket("/ws/voice/{conversation_id}")
async def voice_stream(websocket: WebSocket, conversation_id: UUID, token: str) -> None:
    await websocket.accept()
    try:
        decoded = verify_id_token(token)
    except Exception:  # noqa: BLE001
        await websocket.send_json({"event": "error", "message": "Unauthorized"})
        await websocket.close(code=4401)
        return

    async with AsyncSessionLocal() as session:
        conversation = await session.scalar(select(Conversation).where(Conversation.id == conversation_id))
        if conversation is None:
            await websocket.send_json({"event": "error", "message": "Conversation not found"})
            await websocket.close(code=4404)
            return
        owner = await session.scalar(select(User).where(User.id == conversation.user_id))
        if owner is None or owner.firebase_uid != decoded["uid"]:
            await websocket.send_json({"event": "error", "message": "Unauthorized conversation access"})
            await websocket.close(code=4401)
            return

    audio_queue: asyncio.Queue[bytes | None] = asyncio.Queue()

    async def audio_chunks() -> AsyncIterator[bytes]:
        while True:
            item = await audio_queue.get()
            if item is None:
                break
            yield item

    async def receive_audio() -> str:
        final_text = ""
        while True:
            msg = await websocket.receive()
            if msg["type"] == "websocket.disconnect":
                raise WebSocketDisconnect
            if msg.get("type") != "websocket.receive":
                continue
            payload = msg.get("text")
            if not payload:
                continue
            data = json.loads(payload)
            if data.get("event") != "user_audio_stream":
                continue
            chunk = base64.b64decode(data["audio_chunk"])
            await audio_queue.put(chunk)
            if data.get("end_of_turn"):
                await audio_queue.put(None)
                break

        stt_started = time.perf_counter()
        async for transcript in stt_service.transcribe(audio_chunks()):
            await websocket.send_json({"event": "transcript_partial", "text": transcript["text"]})
            if transcript["is_final"]:
                final_text = transcript["text"]
        metrics_emitter.put_timing("stt_ms", (time.perf_counter() - stt_started) * 1000, str(conversation_id))
        return final_text

    try:
        user_text = await receive_audio()
        if not user_text:
            await websocket.send_json({"event": "error", "message": "No speech recognized"})
            return

        async with AsyncSessionLocal() as session:
            user_turn = ConversationTurn(
                conversation_id=conversation_id,
                role=TurnRole.user,
                text=user_text,
                audio_url=None,
                latency_ms={},
            )
            session.add(user_turn)
            await session.commit()

        state = conversation_runtime.store.get(conversation_id)
        start_total = time.perf_counter()
        llm_start = time.perf_counter()
        process_result = await conversation_runtime.controller.process_user_input(state, user_text)
        question = (
            "Intake complete. I am generating your realistic roadmap now."
            if process_result["completed"]
            else await conversation_runtime.controller.next_question(state)
        )
        metrics_emitter.put_timing(
            "llm_first_token_ms", (time.perf_counter() - llm_start) * 1000, str(conversation_id)
        )

        tts_start = time.perf_counter()
        sentences, remainder = _split_sentences(question)
        if remainder.strip():
            sentences.append(remainder.strip())

        first_audio_sent = False
        full_text_chunks: list[str] = []
        audio_urls: list[str] = []

        for sentence in sentences:
            audio_url, _ = await tts_service.synthesize_sentence(sentence)
            audio_urls.append(audio_url)
            full_text_chunks.append(sentence)
            if not first_audio_sent:
                metrics_emitter.put_timing(
                    "tts_first_byte_ms", (time.perf_counter() - tts_start) * 1000, str(conversation_id)
                )
                first_audio_sent = True
            await websocket.send_json({"event": "ai_response", "text": sentence, "audio_url": audio_url})

        total_ms = (time.perf_counter() - start_total) * 1000
        metrics_emitter.put_timing("total_loop_ms", total_ms, str(conversation_id))
        metrics_emitter.put_timing("voice_loop_ms", total_ms, str(conversation_id))

        latency_breakdown = {"total_loop_ms": total_ms}
        async with AsyncSessionLocal() as session:
            assistant_turn = ConversationTurn(
                conversation_id=conversation_id,
                role=TurnRole.assistant,
                text=" ".join(full_text_chunks),
                audio_url=audio_urls[-1] if audio_urls else None,
                latency_ms=latency_breakdown,
            )
            session.add(assistant_turn)
            chapter = process_result.get("chapter")
            if chapter:
                data_row = await session.scalar(
                    select(IntakeData).where(
                        IntakeData.conversation_id == conversation_id, IntakeData.chapter == chapter
                    )
                )
                chapter_data = state.extracted.get(chapter, {})
                if data_row is None:
                    session.add(
                        IntakeData(
                            conversation_id=conversation_id,
                            chapter=chapter,
                            data=chapter_data,
                            completed_at=datetime.now(timezone.utc),
                        )
                    )
                else:
                    data_row.data = chapter_data
                    data_row.completed_at = datetime.now(timezone.utc)
            if process_result["completed"]:
                conv = await session.scalar(select(Conversation).where(Conversation.id == conversation_id))
                if conv is not None:
                    conv.status = ConversationStatus.complete
                    conv.completed_at = datetime.now(timezone.utc)
                    plan = await plan_generator.generate_and_save(
                        session=session,
                        user_id=conv.user_id,
                        conversation_id=conv.id,
                        intake_data=state.extracted,
                    )
                    assistant_turn.latency_ms["plan_id"] = str(plan.id)
            await session.commit()

    except WebSocketDisconnect:
        return
    except Exception as exc:  # noqa: BLE001
        metrics_emitter.put_count("voice_pipeline_errors", 1.0)
        await websocket.send_json({"event": "error", "message": str(exc)})
