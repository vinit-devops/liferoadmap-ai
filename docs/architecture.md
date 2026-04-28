# LifeMap AI v1 Architecture

## Runtime

- Single EC2 instance in `ap-south-1`
- `nginx` terminates TLS and proxies HTTP/WebSocket to FastAPI
- FastAPI runs with `uvicorn` under systemd

## Voice Pipeline

1. Flutter streams microphone chunks over WebSocket
2. Backend forwards chunks to Deepgram live transcription
3. Final transcription triggers LLM response stream
4. Response is sentence-chunked and sent to ElevenLabs
5. Audio is cached in S3 and served by CloudFront
6. Client receives incremental text + `audio_url`

## Data and Auth

- Firebase Auth verifies user identity via bearer ID token
- Supabase/Postgres stores users, turns, intake data, and plans
- CloudWatch stores logs and voice latency metrics
