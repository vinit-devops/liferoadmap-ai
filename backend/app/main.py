from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.rest import audio, auth, conversations, health, plans, reviews, users
from app.api.ws import voice
from app.config import get_settings
from app.observability.logging import configure_logging
from app.state import audio_warmup

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await audio_warmup.pregenerate_intro_audio()
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Audio warmup skipped: %s", exc)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(reviews.router, prefix="/api")
app.include_router(audio.router, prefix="/api")
app.include_router(voice.router)
