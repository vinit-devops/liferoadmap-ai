from functools import lru_cache

import firebase_admin
from fastapi import HTTPException, status
from firebase_admin import auth, credentials

from app.config import get_settings


@lru_cache(maxsize=1)
def get_firebase_app() -> firebase_admin.App:
    settings = get_settings()
    if settings.firebase_config:
        cred = credentials.Certificate(settings.firebase_config)
        return firebase_admin.initialize_app(cred, name="lifemap")
    return firebase_admin.initialize_app(name="lifemap")


def verify_id_token(token: str) -> dict:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing auth token")
    get_firebase_app()
    try:
        return auth.verify_id_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth token") from exc
