import logging
from pathlib import Path
from uuid import uuid4

import httpx

from backend.core.config import settings

logger = logging.getLogger(__name__)


class ElevenLabsTTSService:
    def __init__(self) -> None:
        self.output_dir = Path(settings.audio_output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def synthesize_to_file(self, text: str) -> str:
        if not settings.elevenlabs_api_key:
            raise RuntimeError("ELEVENLABS_API_KEY is not configured")
        if not settings.elevenlabs_voice_id:
            raise RuntimeError("ELEVENLABS_VOICE_ID is not configured")

        output_path = self.output_dir / f"{uuid4().hex}.mp3"
        url = (
            f"https://api.elevenlabs.io/v1/text-to-speech/"
            f"{settings.elevenlabs_voice_id}/stream"
        )
        params = {"output_format": settings.elevenlabs_output_format}
        payload = {
            "text": text,
            "model_id": settings.elevenlabs_model,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
        }
        headers = {
            "xi-api-key": settings.elevenlabs_api_key,
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
        }

        logger.info("elevenlabs.tts.start")
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream("POST", url, params=params, json=payload, headers=headers) as response:
                response.raise_for_status()
                with output_path.open("wb") as handle:
                    async for chunk in response.aiter_bytes():
                        handle.write(chunk)

        logger.info("elevenlabs.tts.done", extra={"path": str(output_path)})
        return str(output_path)
