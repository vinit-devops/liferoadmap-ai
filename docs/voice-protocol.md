# WebSocket Voice Protocol

## Endpoint

- `GET /ws/voice/{conversation_id}?token=<firebase_id_token>`

## Client to Server Events

```json
{
  "event": "user_audio_stream",
  "audio_chunk": "<base64>"
}
```

## Server to Client Events

### Partial transcript

```json
{
  "event": "transcript_partial",
  "text": "partial recognized text"
}
```

### AI text and audio

```json
{
  "event": "ai_response",
  "text": "assistant response chunk",
  "audio_url": "https://cdn.example.com/tts/hash.mp3"
}
```

### Error

```json
{
  "event": "error",
  "message": "human-readable error"
}
```
