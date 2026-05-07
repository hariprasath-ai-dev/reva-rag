from fastapi import APIRouter

from backend.core.config import settings
from backend.core.dependencies import get_rag_service
from backend.models.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    kb_documents = None
    try:
        kb_documents = get_rag_service().vector_store.document_count()
    except Exception:
        kb_documents = None

    return HealthResponse(
        status="ok",
        kb_documents=kb_documents,
        configured={
            "mongodb": bool(settings.mongodb_uri),
            "groq": bool(settings.groq_api_key),
            "deepgram": bool(settings.deepgram_api_key),
            "elevenlabs": bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
            "livekit": bool(settings.livekit_api_key and settings.livekit_api_secret),
        },
    )
