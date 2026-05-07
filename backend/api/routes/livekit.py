from fastapi import APIRouter, Depends, HTTPException

from backend.core.config import settings
from backend.core.dependencies import get_livekit_token_service
from backend.models.schemas import LiveKitTokenRequest, LiveKitTokenResponse
from backend.services.livekit.token_service import LiveKitTokenService

router = APIRouter()


@router.post("/livekit/token", response_model=LiveKitTokenResponse)
async def livekit_token(
    request: LiveKitTokenRequest,
    token_service: LiveKitTokenService = Depends(get_livekit_token_service),
) -> LiveKitTokenResponse:
    try:
        token = token_service.create_token(identity=request.identity, room=request.room)
        return LiveKitTokenResponse(url=settings.livekit_browser_url or settings.livekit_url, token=token)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
