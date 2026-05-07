import logging

import httpx

from backend.core.config import settings
from backend.models.schemas import SourceChunk
from backend.services.prompts.prompt_store import PromptStore

logger = logging.getLogger(__name__)


class GroqLLMService:
    def __init__(self, prompt_store: PromptStore) -> None:
        self.prompt_store = prompt_store

    async def generate_answer(self, query: str, sources: list[SourceChunk]) -> str:
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        logger.info("groq.generate.start", extra={"model": settings.groq_model, "sources": len(sources)})
        context = "\n\n".join(
            f"[{index + 1}] {source.filename} chunk {source.chunk_index}\n{source.text}"
            for index, source in enumerate(sources)
        )
        user_prompt = (
            "Use the retrieved context to answer. Keep the answer concise for voice. "
            "Mention the source filename if the answer is based on uploaded documents.\n\n"
            f"Retrieved context:\n{context or 'No relevant context was found.'}\n\n"
            f"User question:\n{query}"
        )
        payload = {
            "model": settings.groq_model,
            "messages": [
                {"role": "system", "content": self.prompt_store.get()},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": settings.groq_max_tokens,
        }
        headers = {"Authorization": f"Bearer {settings.groq_api_key}"}
        async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
            response = await client.post(f"{settings.groq_base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        answer = data["choices"][0]["message"]["content"].strip()
        logger.info("groq.generate.done", extra={"characters": len(answer)})
        return answer
