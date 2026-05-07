from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    configured: dict[str, bool]
    kb_documents: int | None = None


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks_indexed: int


class SourceChunk(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    text: str
    score: float


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=4, ge=1, le=10)
    document_ids: list[str] | None = None


class QueryResponse(BaseModel):
    transcript: str
    answer: str
    sources: list[SourceChunk]
    audio_url: str | None = None


class PromptRequest(BaseModel):
    system_prompt: str = Field(..., min_length=1)


class PromptResponse(BaseModel):
    system_prompt: str


class LiveKitTokenRequest(BaseModel):
    identity: str = Field(..., min_length=1)
    room: str = Field(..., min_length=1)


class LiveKitTokenResponse(BaseModel):
    url: str
    token: str


class DocumentRecord(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    status: str


class DeleteDocumentResponse(BaseModel):
    document_id: str
    deleted: bool
    chunks_deleted: int


class DocumentSelectionRequest(BaseModel):
    document_ids: list[str] = Field(default_factory=list)


class DocumentSelectionResponse(BaseModel):
    document_ids: list[str]
