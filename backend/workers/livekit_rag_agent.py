import json
import logging
import os

from backend.core.config import settings
from backend.core.dependencies import get_document_selection_store, get_prompt_store, get_rag_service

logger = logging.getLogger(__name__)


def _sync_provider_env() -> None:
    if settings.groq_api_key:
        os.environ.setdefault("GROQ_API_KEY", settings.groq_api_key)
    if settings.deepgram_api_key:
        os.environ.setdefault("DEEPGRAM_API_KEY", settings.deepgram_api_key)
    if settings.elevenlabs_api_key:
        os.environ.setdefault("ELEVEN_API_KEY", settings.elevenlabs_api_key)
        os.environ.setdefault("ELEVENLABS_API_KEY", settings.elevenlabs_api_key)


_sync_provider_env()

from livekit import agents  # noqa: E402
from livekit.agents import Agent, AgentSession, ChatContext, ChatMessage  # noqa: E402
from livekit.plugins import deepgram, elevenlabs, groq, silero  # noqa: E402


class RevaRAGAgent(Agent):
    def __init__(self, room) -> None:
        self.room = room
        super().__init__(instructions=get_prompt_store().get())

    async def on_user_turn_completed(
        self,
        turn_ctx: ChatContext,
        new_message: ChatMessage,
    ) -> None:
        text_content = new_message.text_content
        if callable(text_content):
            text_content = text_content()
        query = str(text_content or "").strip()
        if not query:
            return

        turn_ctx.add_message(
            role="system",
            content=f"Current REVA system prompt from the control UI:\n{get_prompt_store().get()}",
        )

        selected_document_ids = get_document_selection_store().get()
        sources = await get_rag_service().retrieve(
            query,
            top_k=settings.rag_top_k,
            document_ids=selected_document_ids,
        )
        if not sources:
            if selected_document_ids:
                turn_ctx.add_message(
                    role="system",
                    content=(
                        "No relevant chunks were found inside the currently selected "
                        "documents. Tell the user the selected documents do not contain "
                        "enough information for this question."
                    ),
                )
            return

        await self.room.local_participant.publish_data(
            json.dumps(
                {
                    "type": "rag_sources",
                    "query": query,
                    "sources": [
                        {
                            "document_id": source.document_id,
                            "filename": source.filename,
                            "chunk_index": source.chunk_index,
                            "score": source.score,
                            "text": source.text[:900],
                        }
                        for source in sources
                    ],
                }
            ),
            reliable=True,
            topic="reva.rag.sources",
        )
        logger.info("livekit.rag_sources.published", extra={"source_count": len(sources)})

        rag_content = "\n\n".join(
            f"Source: {source.filename}, chunk {source.chunk_index}\n{source.text}"
            for source in sources
        )
        turn_ctx.add_message(
            role="system",
            content=(
                "Additional knowledge-base context relevant to the user's latest "
                f"message:\n{rag_content}"
            ),
        )


async def entrypoint(ctx: agents.JobContext) -> None:
    await get_rag_service().embeddings.warmup()
    await ctx.connect()

    session = AgentSession(
        stt=deepgram.STT(model=settings.deepgram_model, language=settings.deepgram_language),
        llm=groq.LLM(model=settings.groq_model),
        tts=elevenlabs.TTS(
            voice_id=settings.elevenlabs_voice_id,
            model=settings.elevenlabs_model,
            encoding=settings.elevenlabs_output_format,
            api_key=settings.elevenlabs_api_key,
        ),
        vad=silero.VAD.load(),
    )

    await session.start(room=ctx.room, agent=RevaRAGAgent(ctx.room))
    await session.generate_reply(
        instructions="Briefly greet the user as REVA and ask how you can help with the uploaded documents."
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
