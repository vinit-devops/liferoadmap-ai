import json
from collections.abc import AsyncIterator

from anthropic import AsyncAnthropic

from app.services.llm.base import LLMProvider


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def stream_response(self, system_prompt: str, messages: list[dict]) -> AsyncIterator[str]:
        user_content = "\n".join(m["content"] for m in messages if m["role"] == "user")
        stream = await self._client.messages.create(
            model=self._model,
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
            stream=True,
        )
        async for event in stream:
            if event.type == "content_block_delta" and getattr(event.delta, "text", None):
                yield event.delta.text

    async def generate_json(self, system_prompt: str, user_input: dict, json_schema: dict) -> dict:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1500,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": json.dumps({"user_input": user_input, "json_schema": json_schema}),
                }
            ],
        )
        chunks: list[str] = []
        for block in response.content:
            if hasattr(block, "text"):
                chunks.append(block.text)
        return json.loads("".join(chunks))
