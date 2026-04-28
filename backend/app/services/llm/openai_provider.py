import json
from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.services.llm.base import LLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def stream_response(self, system_prompt: str, messages: list[dict]) -> AsyncIterator[str]:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "system", "content": system_prompt}, *messages],
            stream=True,
            temperature=0.5,
        )
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def generate_json(self, system_prompt: str, user_input: dict, json_schema: dict) -> dict:
        completion = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps({"user_input": user_input, "json_schema": json_schema}),
                },
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = completion.choices[0].message.content or "{}"
        return json.loads(content)
