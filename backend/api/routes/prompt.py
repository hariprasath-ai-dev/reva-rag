from fastapi import APIRouter, Depends

from backend.core.dependencies import get_prompt_store
from backend.models.schemas import PromptRequest, PromptResponse
from backend.services.prompts.prompt_store import PromptStore

router = APIRouter()


@router.get("/prompt", response_model=PromptResponse)
async def get_prompt(prompt_store: PromptStore = Depends(get_prompt_store)) -> PromptResponse:
    return PromptResponse(system_prompt=prompt_store.get())


@router.post("/update-prompt", response_model=PromptResponse)
async def update_prompt(
    request: PromptRequest,
    prompt_store: PromptStore = Depends(get_prompt_store),
) -> PromptResponse:
    prompt_store.update(request.system_prompt)
    return PromptResponse(system_prompt=prompt_store.get())
