from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.core.dependencies import get_document_selection_store, get_orchestrator
from backend.models.schemas import QueryRequest, QueryResponse
from backend.services.documents.document_selection_store import DocumentSelectionStore
from backend.services.orchestration.voice_orchestrator import VoiceOrchestrator

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query(
    request: QueryRequest,
    orchestrator: VoiceOrchestrator = Depends(get_orchestrator),
    selection_store: DocumentSelectionStore = Depends(get_document_selection_store),
) -> QueryResponse:
    try:
        document_ids = request.document_ids if request.document_ids is not None else selection_store.get()
        result = await orchestrator.handle_text_query(
            request.query,
            top_k=request.top_k,
            document_ids=document_ids,
        )
        return QueryResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/voice-query")
async def voice_query(
    audio: UploadFile = File(...),
    top_k: int = Form(default=4),
    orchestrator: VoiceOrchestrator = Depends(get_orchestrator),
    selection_store: DocumentSelectionStore = Depends(get_document_selection_store),
):
    try:
        audio_bytes = await audio.read()
        result = await orchestrator.handle_voice_query(
            audio_bytes,
            content_type=audio.content_type or "audio/wav",
            top_k=top_k,
            document_ids=selection_store.get(),
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return FileResponse(
        result["audio_path"],
        media_type="audio/mpeg",
        filename="agent-response.mp3",
        headers={"X-Transcript": result["transcript"], "X-Answer": result["answer"]},
    )
