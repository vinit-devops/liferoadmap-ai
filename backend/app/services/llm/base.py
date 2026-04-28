from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class LLMProvider(ABC):
    @abstractmethod
    async def stream_response(self, system_prompt: str, messages: list[dict]) -> AsyncIterator[str]:
        raise NotImplementedError

    @abstractmethod
    async def generate_json(
        self,
        system_prompt: str,
        user_input: dict,
        json_schema: dict,
    ) -> dict:
        raise NotImplementedError
