import asyncio
import base64
import json
import statistics
import time
from dataclasses import dataclass

import websockets


@dataclass
class ProbeResult:
    transcript_partial_ms: float
    first_ai_response_ms: float
    total_ms: float


async def run_probe(ws_url: str, token: str, conversation_id: str, audio_chunk: bytes) -> ProbeResult:
    start = time.perf_counter()
    first_partial = None
    first_ai = None
    async with websockets.connect(f"{ws_url}/ws/voice/{conversation_id}?token={token}", max_size=2_000_000) as ws:
        payload = {
            "event": "user_audio_stream",
            "audio_chunk": base64.b64encode(audio_chunk).decode("utf-8"),
            "end_of_turn": True,
        }
        await ws.send(json.dumps(payload))
        while True:
            message = await ws.recv()
            data = json.loads(message)
            now_ms = (time.perf_counter() - start) * 1000
            if data["event"] == "transcript_partial" and first_partial is None:
                first_partial = now_ms
            if data["event"] == "ai_response":
                first_ai = now_ms if first_ai is None else first_ai
                break
    return ProbeResult(
        transcript_partial_ms=first_partial or 0,
        first_ai_response_ms=first_ai or 0,
        total_ms=(time.perf_counter() - start) * 1000,
    )


async def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--ws-url", required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--conversation-id", required=True)
    parser.add_argument("--audio-file", required=True)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()

    audio = open(args.audio_file, "rb").read()
    results: list[ProbeResult] = []
    for _ in range(args.runs):
        results.append(await run_probe(args.ws_url, args.token, args.conversation_id, audio))

    p95_total = statistics.quantiles([r.total_ms for r in results], n=20)[-1] if len(results) >= 2 else results[0].total_ms
    print(
        json.dumps(
            {
                "runs": args.runs,
                "avg_transcript_partial_ms": statistics.mean([r.transcript_partial_ms for r in results]),
                "avg_first_ai_response_ms": statistics.mean([r.first_ai_response_ms for r in results]),
                "avg_total_ms": statistics.mean([r.total_ms for r in results]),
                "p95_total_ms": p95_total,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
