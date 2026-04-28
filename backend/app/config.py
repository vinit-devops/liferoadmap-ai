from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LifeMap AI"
    app_env: str = "development"
    log_level: str = "INFO"
    allowed_origins: list[str] = Field(default_factory=lambda: ["*"])

    database_url: str

    llm_primary_provider: Literal["openai", "anthropic"] = "openai"
    llm_fallback_provider: Literal["openai", "anthropic"] = "anthropic"
    llm_model_primary: str = "gpt-4o"
    llm_model_fallback: str = "claude-3-5-sonnet-latest"
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    deepgram_api_key: str
    deepgram_model: str = "nova-2"
    elevenlabs_api_key: str
    elevenlabs_voice_id: str
    audio_storage_mode: Literal["s3", "local"] = "s3"
    local_audio_base_url: str = "http://localhost:8000"
    local_audio_dir: str = "local-audio-cache"

    aws_region: str = "ap-south-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    s3_bucket: str = ""
    cloudfront_domain: str = ""

    firebase_project_id: str
    firebase_config: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
