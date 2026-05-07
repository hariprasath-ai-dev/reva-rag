from fastapi import APIRouter

from backend.api.routes.documents import router as documents_router
from backend.api.routes.health import router as health_router
from backend.api.routes.livekit import router as livekit_router
from backend.api.routes.prompt import router as prompt_router
from backend.api.routes.query import router as query_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(documents_router, tags=["documents"])
api_router.include_router(query_router, tags=["query"])
api_router.include_router(prompt_router, tags=["prompt"])
api_router.include_router(livekit_router, tags=["livekit"])
