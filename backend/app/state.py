from app.config import get_settings
from app.observability.metrics import MetricsEmitter
from app.services.audio.cache import AudioWarmupService
from app.services.conversation.controller import ConversationController
from app.services.conversation.runtime import ConversationRuntime
from app.services.llm.router import LLMService
from app.services.plan.generator import PlanGenerator
from app.services.stt.deepgram_stream import DeepgramStreamingClient
from app.services.tts.elevenlabs_stream import ElevenLabsTTSService

settings = get_settings()

llm_service = LLMService(settings)
tts_service = ElevenLabsTTSService(settings)
stt_service = DeepgramStreamingClient(settings)
conversation_controller = ConversationController(llm_service)
conversation_runtime = ConversationRuntime(conversation_controller)
plan_generator = PlanGenerator(llm_service)
metrics_emitter = MetricsEmitter(settings)
audio_warmup = AudioWarmupService(tts_service)
