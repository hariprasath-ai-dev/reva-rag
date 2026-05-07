import logging

from backend.core.config import settings

logger = logging.getLogger(__name__)


class LiveKitTokenService:
    def create_token(self, identity: str, room: str) -> str:
        if not settings.livekit_api_key or not settings.livekit_api_secret:
            raise RuntimeError("LiveKit credentials are not configured")

        try:
            from livekit import api
        except ImportError as exc:
            raise RuntimeError("Install livekit-api to create LiveKit tokens") from exc

        token = (
            api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
            .with_identity(identity)
            .with_grants(api.VideoGrants(room_join=True, room=room))
            .to_jwt()
        )
        logger.info("livekit.token.created", extra={"room": room, "identity": identity})
        return token
