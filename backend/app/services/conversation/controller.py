from dataclasses import dataclass, field

from app.services.conversation.chapters import CHAPTERS, Chapter
from app.services.llm.router import LLMService


QUESTION_SYSTEM_PROMPT = (
    "You are a direct, respectful interviewer. Ask one concise question at a time."
    " Do not flatter. Keep focus on realistic planning constraints."
)

EXTRACTION_SYSTEM_PROMPT = (
    "Extract structured values from user text. Return only valid JSON matching schema."
)

CONTRADICTION_SYSTEM_PROMPT = (
    "Identify contradictions between prior intake data and latest user input."
    " Return JSON with contradictions array and followup_needed boolean."
)

CONTRADICTION_SCHEMA = {
    "type": "object",
    "properties": {
        "contradictions": {"type": "array", "items": {"type": "string"}},
        "followup_needed": {"type": "boolean"},
    },
    "required": ["contradictions", "followup_needed"],
}


@dataclass
class ConversationState:
    chapter_index: int = 0
    followups_used: dict[str, int] = field(default_factory=dict)
    extracted: dict[str, dict] = field(default_factory=dict)
    contradictions: list[str] = field(default_factory=list)


class ConversationController:
    def __init__(self, llm_service: LLMService, max_followups: int = 3) -> None:
        self._llm = llm_service
        self._max_followups = max_followups

    def _current_chapter(self, state: ConversationState) -> Chapter | None:
        if state.chapter_index >= len(CHAPTERS):
            return None
        return CHAPTERS[state.chapter_index]

    async def next_question(self, state: ConversationState) -> str:
        chapter = self._current_chapter(state)
        if chapter is None:
            return "We have enough context. I will now generate your roadmap."
        prompt = (
            f"Chapter: {chapter.key}\n"
            f"Objective: {chapter.objective}\n"
            f"Existing data: {state.extracted.get(chapter.key, {})}\n"
            f"Ask the next best question."
        )
        result = await self._llm.generate_response(
            QUESTION_SYSTEM_PROMPT,
            {"prompt": prompt},
            {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        )
        return result["question"]

    async def process_user_input(self, state: ConversationState, user_text: str) -> dict:
        chapter = self._current_chapter(state)
        if chapter is None:
            return {"completed": True, "followup_needed": False, "chapter": None}

        extracted = await self._llm.generate_response(
            EXTRACTION_SYSTEM_PROMPT,
            {"chapter": chapter.key, "text": user_text},
            chapter.extraction_schema,
        )
        existing = state.extracted.get(chapter.key, {})
        merged = {**existing, **extracted}
        state.extracted[chapter.key] = merged

        contradiction_result = await self._llm.generate_response(
            CONTRADICTION_SYSTEM_PROMPT,
            {"all_data": state.extracted, "latest_input": user_text},
            CONTRADICTION_SCHEMA,
        )
        state.contradictions = contradiction_result["contradictions"]
        followup_needed = contradiction_result["followup_needed"]

        chapter_followups = state.followups_used.get(chapter.key, 0)
        chapter_complete = self._is_chapter_complete(chapter, merged)
        if chapter_complete and not followup_needed:
            state.chapter_index += 1
            return {"completed": state.chapter_index >= len(CHAPTERS), "followup_needed": False, "chapter": chapter.key}

        if chapter_followups >= self._max_followups:
            state.chapter_index += 1
            return {"completed": state.chapter_index >= len(CHAPTERS), "followup_needed": False, "chapter": chapter.key}

        state.followups_used[chapter.key] = chapter_followups + 1
        return {"completed": False, "followup_needed": True, "chapter": chapter.key}

    def _is_chapter_complete(self, chapter: Chapter, values: dict) -> bool:
        required = chapter.extraction_schema.get("required", [])
        return all(values.get(key) not in (None, "", []) for key in required)
