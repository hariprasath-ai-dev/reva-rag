import logging

import httpx

from backend.core.config import settings

logger = logging.getLogger(__name__)


class DeepgramSTTService:
    async def transcribe_audio(self, audio: bytes, content_type: str = "audio/wav") -> str:
        if not settings.deepgram_api_key:
            raise RuntimeError("DEEPGRAM_API_KEY is not configured")

        logger.info("deepgram.transcribe.start")
        params = {
            "model": settings.deepgram_model,
            "language": settings.deepgram_language,
            "smart_format": "true",
            "punctuate": "true",
        }
        headers = {
            "Authorization": f"Token {settings.deepgram_api_key}",
            "Content-Type": content_type,
        }
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post("https://api.deepgram.com/v1/listen", params=params, headers=headers, content=audio)
            response.raise_for_status()
            data = response.json()

        transcript = (
            data.get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [{}])[0]
            .get("transcript", "")
            .strip()
        )
        logger.info("deepgram.transcribe.done", extra={"characters": len(transcript)})
        return transcript
