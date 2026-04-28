import hashlib
from io import BytesIO
from pathlib import Path

import boto3
import httpx

from app.config import Settings


class ElevenLabsTTSService:
    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.elevenlabs_api_key
        self._voice_id = settings.elevenlabs_voice_id
        self._audio_storage_mode = settings.audio_storage_mode
        self._s3_bucket = settings.s3_bucket
        self._cloudfront_domain = settings.cloudfront_domain
        self._local_audio_base_url = settings.local_audio_base_url.rstrip("/")
        self._local_audio_dir = Path(settings.local_audio_dir)
        self._local_audio_dir.mkdir(parents=True, exist_ok=True)
        self._s3 = None
        if self._audio_storage_mode == "s3":
            self._s3 = boto3.client(
                "s3",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

    def _cache_key(self, text: str) -> str:
        digest = hashlib.sha256(f"{self._voice_id}:{text}".encode("utf-8")).hexdigest()
        return f"tts/{digest}.mp3"

    async def synthesize_sentence(self, text: str) -> tuple[str, bytes]:
        key = self._cache_key(text)
        if self._audio_storage_mode == "local":
            local_path = self._local_path_for_key(key)
            if local_path.exists():
                return self._url_for_key(key), b""
        else:
            try:
                if self._s3 is not None:
                    self._s3.head_object(Bucket=self._s3_bucket, Key=key)
                    return self._url_for_key(key), b""
            except Exception:  # noqa: BLE001
                pass

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self._voice_id}/stream"
        headers = {"xi-api-key": self._api_key, "Accept": "audio/mpeg"}
        body = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.7},
        }
        output = BytesIO()
        async with httpx.AsyncClient(timeout=45.0) as client:
            async with client.stream("POST", url, headers=headers, json=body) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    output.write(chunk)
        audio_bytes = output.getvalue()
        if self._audio_storage_mode == "local":
            local_path = self._local_path_for_key(key)
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_bytes(audio_bytes)
        elif self._s3 is not None:
            self._s3.put_object(
                Bucket=self._s3_bucket,
                Key=key,
                Body=audio_bytes,
                ContentType="audio/mpeg",
                CacheControl="public, max-age=604800",
            )
        return self._url_for_key(key), audio_bytes

    def _url_for_key(self, key: str) -> str:
        if self._audio_storage_mode == "local":
            return f"{self._local_audio_base_url}/api/audio/{key}"
        return f"https://{self._cloudfront_domain}/{key}"

    def _local_path_for_key(self, key: str) -> Path:
        return self._local_audio_dir / key
