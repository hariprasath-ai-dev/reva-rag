import logging

from backend.core.config import settings
from backend.services.llm.groq_llm_service import GroqLLMService
from backend.services.rag.rag_service import RAGService
from backend.services.stt.deepgram_stt_service import DeepgramSTTService
from backend.services.tts.elevenlabs_tts_service import ElevenLabsTTSService

logger = logging.getLogger(__name__)


class VoiceOrchestrator:
    def __init__(
        self,
        rag_service: RAGService,
        llm_service: GroqLLMService,
        stt_service: DeepgramSTTService,
        tts_service: ElevenLabsTTSService,
    ) -> None:
        self.rag_service = rag_service
        self.llm_service = llm_service
        self.stt_service = stt_service
        self.tts_service = tts_service

    async def handle_text_query(
        self,
        query: str,
        top_k: int | None = None,
        document_ids: list[str] | None = None,
    ) -> dict:
        logger.info("orchestrator.text.start")
        sources = await self.rag_service.retrieve(query, top_k or settings.rag_top_k, document_ids=document_ids)
        answer = await self.llm_service.generate_answer(query, sources)
        logger.info("orchestrator.text.done")
        return {"transcript": query, "answer": answer, "sources": sources, "audio_url": None}

    async def handle_voice_query(
        self,
        audio: bytes,
        content_type: str,
        top_k: int | None = None,
        document_ids: list[str] | None = None,
    ) -> dict:
        logger.info("orchestrator.voice.start")
        transcript = await self.stt_service.transcribe_audio(audio, content_type=content_type)
        sources = await self.rag_service.retrieve(transcript, top_k or settings.rag_top_k, document_ids=document_ids)
        answer = await self.llm_service.generate_answer(transcript, sources)
        audio_path = await self.tts_service.synthesize_to_file(answer)
        logger.info("orchestrator.voice.done")
        return {"transcript": transcript, "answer": answer, "sources": sources, "audio_path": audio_path}
