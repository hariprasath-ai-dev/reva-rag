from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.core.dependencies import get_document_selection_store, get_rag_service
from backend.models.schemas import (
    DeleteDocumentResponse,
    DocumentRecord,
    DocumentSelectionRequest,
    DocumentSelectionResponse,
    UploadResponse,
)
from backend.services.documents.document_selection_store import DocumentSelectionStore
from backend.services.rag.rag_service import RAGService

router = APIRouter()


@router.post("/upload-doc", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    rag_service: RAGService = Depends(get_rag_service),
) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename")

    try:
        content = await file.read()
        return await rag_service.ingest_document(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/documents", response_model=list[DocumentRecord])
async def list_documents(rag_service: RAGService = Depends(get_rag_service)) -> list[DocumentRecord]:
    try:
        return rag_service.vector_store.list_documents()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.delete("/documents/{document_id}", response_model=DeleteDocumentResponse)
async def delete_document(
    document_id: str,
    rag_service: RAGService = Depends(get_rag_service),
    selection_store: DocumentSelectionStore = Depends(get_document_selection_store),
) -> DeleteDocumentResponse:
    try:
        result = rag_service.delete_document(document_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not result.deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    selection_store.remove(document_id)
    return result


@router.get("/documents/selection", response_model=DocumentSelectionResponse)
async def get_document_selection(
    selection_store: DocumentSelectionStore = Depends(get_document_selection_store),
) -> DocumentSelectionResponse:
    return DocumentSelectionResponse(document_ids=selection_store.get())


@router.post("/documents/selection", response_model=DocumentSelectionResponse)
async def update_document_selection(
    request: DocumentSelectionRequest,
    rag_service: RAGService = Depends(get_rag_service),
    selection_store: DocumentSelectionStore = Depends(get_document_selection_store),
) -> DocumentSelectionResponse:
    known_ids = {document.document_id for document in rag_service.vector_store.list_documents()}
    unknown_ids = [document_id for document_id in request.document_ids if document_id not in known_ids]
    if unknown_ids:
        raise HTTPException(status_code=400, detail=f"Unknown document ids: {', '.join(unknown_ids)}")
    return DocumentSelectionResponse(document_ids=selection_store.update(request.document_ids))
