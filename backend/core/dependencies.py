from functools import lru_cache

from backend.services.documents.chunker import TextChunker
from backend.services.documents.document_selection_store import DocumentSelectionStore
from backend.services.documents.document_parser import DocumentParser
from backend.services.embeddings.fastembed_embedding_service import FastEmbedEmbeddingService
from backend.services.livekit.token_service import LiveKitTokenService
from backend.services.llm.groq_llm_service import GroqLLMService
from backend.services.orchestration.voice_orchestrator import VoiceOrchestrator
from backend.services.prompts.prompt_store import PromptStore
from backend.services.rag.rag_service import RAGService
from backend.services.stt.deepgram_stt_service import DeepgramSTTService
from backend.services.tts.elevenlabs_tts_service import ElevenLabsTTSService
from backend.services.vector_store.mongodb_vector_store import MongoDBVectorStore


@lru_cache
def get_prompt_store() -> PromptStore:
    return PromptStore()


@lru_cache
def get_document_selection_store() -> DocumentSelectionStore:
    return DocumentSelectionStore()


@lru_cache
def get_rag_service() -> RAGService:
    return RAGService(
        parser=DocumentParser(),
        chunker=TextChunker(),
        embeddings=FastEmbedEmbeddingService(),
        vector_store=MongoDBVectorStore(),
    )


@lru_cache
def get_orchestrator() -> VoiceOrchestrator:
    return VoiceOrchestrator(
        rag_service=get_rag_service(),
        llm_service=GroqLLMService(prompt_store=get_prompt_store()),
        stt_service=DeepgramSTTService(),
        tts_service=ElevenLabsTTSService(),
    )


@lru_cache
def get_livekit_token_service() -> LiveKitTokenService:
    return LiveKitTokenService()
