from app.services.tts.elevenlabs_stream import ElevenLabsTTSService


class AudioWarmupService:
    def __init__(self, tts_service: ElevenLabsTTSService) -> None:
        self._tts = tts_service

    async def pregenerate_intro_audio(self) -> None:
        prompts = [
            "Let's get a truthful baseline. What does your current week look like?",
            "What exact outcome do you want in the next twelve months?",
            "What constraints are non negotiable for you right now?",
        ]
        for prompt in prompts:
            await self._tts.synthesize_sentence(prompt)
