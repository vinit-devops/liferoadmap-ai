from collections.abc import AsyncIterator

import jsonschema
from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential

from app.config import Settings
from app.services.llm.anthropic_provider import AnthropicProvider
from app.services.llm.base import LLMProvider
from app.services.llm.openai_provider import OpenAIProvider


class LLMService:
    def __init__(self, settings: Settings) -> None:
        provider_models = {
            settings.llm_primary_provider: settings.llm_model_primary,
            settings.llm_fallback_provider: settings.llm_model_fallback,
        }
        self._providers: dict[str, LLMProvider] = {
            "openai": OpenAIProvider(settings.openai_api_key, provider_models.get("openai", settings.llm_model_primary)),
            "anthropic": AnthropicProvider(
                settings.anthropic_api_key,
                provider_models.get("anthropic", settings.llm_model_fallback),
            ),
        }
        self._primary = settings.llm_primary_provider
        self._fallback = settings.llm_fallback_provider

    async def stream_response(self, system_prompt: str, messages: list[dict]) -> AsyncIterator[str]:
        for provider_name in [self._primary, self._fallback]:
            provider = self._providers[provider_name]
            try:
                async for chunk in provider.stream_response(system_prompt, messages):
                    yield chunk
                return
            except Exception:  # noqa: BLE001
                continue
        raise RuntimeError("Both LLM providers failed for stream_response")

    async def generate_response(self, system_prompt: str, user_input: dict, json_schema: dict) -> dict:
        for provider_name in [self._primary, self._fallback]:
            provider = self._providers[provider_name]
            try:
                async for attempt in AsyncRetrying(
                    wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
                    stop=stop_after_attempt(2),
                ):
                    with attempt:
                        payload = await provider.generate_json(system_prompt, user_input, json_schema)
                        jsonschema.validate(instance=payload, schema=json_schema)
                        return payload
            except Exception:  # noqa: BLE001
                continue
        raise RuntimeError("Both LLM providers failed for generate_response")
