from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Plan
from app.services.llm.router import LLMService
from app.services.plan.prompts import PLAN_SCHEMA, PLAN_SYSTEM_PROMPT


class PlanGenerator:
    def __init__(self, llm_service: LLMService) -> None:
        self._llm = llm_service

    async def generate_and_save(
        self,
        session: AsyncSession,
        user_id: UUID,
        conversation_id: UUID,
        intake_data: dict,
        version: int = 1,
    ) -> Plan:
        payload = await self._llm.generate_response(
            system_prompt=PLAN_SYSTEM_PROMPT,
            user_input=intake_data,
            json_schema=PLAN_SCHEMA,
        )
        plan = Plan(
            user_id=user_id,
            conversation_id=conversation_id,
            content=payload,
            version=version,
        )
        session.add(plan)
        await session.commit()
        await session.refresh(plan)
        return plan
