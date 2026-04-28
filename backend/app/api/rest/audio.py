from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.config import get_settings

router = APIRouter(prefix="/audio", tags=["audio"])


@router.get("/{audio_key:path}")
async def get_audio(audio_key: str) -> FileResponse:
    settings = get_settings()
    base_dir = Path(settings.local_audio_dir).resolve()
    requested = (base_dir / audio_key).resolve()

    if not str(requested).startswith(str(base_dir)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid audio path")
    if not requested.exists() or not requested.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio not found")
    return FileResponse(path=requested, media_type="audio/mpeg")
