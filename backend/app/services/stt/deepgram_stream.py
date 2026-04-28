import asyncio
import json
from collections.abc import AsyncIterator

import websockets

from app.config import Settings


class DeepgramStreamingClient:
    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.deepgram_api_key
        self._model = settings.deepgram_model
        self._ws_url = (
            "wss://api.deepgram.com/v1/listen"
            f"?model={self._model}&language=en-IN&interim_results=true&smart_format=true&endpointing=300"
        )

    async def transcribe(self, audio_chunks: AsyncIterator[bytes]) -> AsyncIterator[dict]:
        headers = {"Authorization": f"Token {self._api_key}"}
        async with websockets.connect(self._ws_url, additional_headers=headers, max_size=4_194_304) as ws:
            queue: asyncio.Queue[dict | None] = asyncio.Queue()

            async def sender() -> None:
                async for chunk in audio_chunks:
                    await ws.send(chunk)
                await ws.send(json.dumps({"type": "CloseStream"}))

            async def receiver() -> None:
                async for message in ws:
                    payload = json.loads(message)
                    if payload.get("type") == "Results":
                        alternatives = payload.get("channel", {}).get("alternatives", [])
                        if not alternatives:
                            continue
                        transcript = alternatives[0].get("transcript", "").strip()
                        if transcript:
                            await queue.put(
                                {
                                    "text": transcript,
                                    "is_final": payload.get("is_final", False),
                                    "speech_final": payload.get("speech_final", False),
                                }
                            )
                await queue.put(None)

            send_task = asyncio.create_task(sender())
            recv_task = asyncio.create_task(receiver())

            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item

            await send_task
            await recv_task
