# Integration and Latency Validation

## Staging Validation Steps

1. Provision infra from `infra/terraform`.
2. Deploy backend using `infra/deploy.sh`.
3. Seed a test conversation via `POST /api/conversations`.
4. Run:

```bash
cd backend
python scripts/latency_probe.py \
  --ws-url wss://<staging-domain> \
  --token <firebase-id-token> \
  --conversation-id <conversation-id> \
  --audio-file ./fixtures/sample_utt.pcm \
  --runs 15
```

## Success Criteria

- `p95_total_ms < 2500`
- `avg_first_ai_response_ms < 1700`
- CloudWatch `voice_pipeline_errors` near zero

## Tuning Knobs

- Increase uvicorn workers from 2 to 3 when CPU sustained >65%
- Keep Deepgram model `nova-2` for speed; disable add-on formatting if needed
- Reduce TTS sentence size to shorter chunks (faster first byte)
- Prefer India region for all latency-sensitive dependencies
- Prewarm intro audios and top follow-up prompts
