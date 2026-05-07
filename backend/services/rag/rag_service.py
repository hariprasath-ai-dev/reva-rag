import logging

from backend.models.schemas import DeleteDocumentResponse, SourceChunk, UploadResponse
from backend.services.documents.chunker import TextChunker
from backend.services.documents.document_parser import DocumentParser
from backend.services.embeddings.fastembed_embedding_service import FastEmbedEmbeddingService
from backend.services.vector_store.mongodb_vector_store import MongoDBVectorStore

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(
        self,
        parser: DocumentParser,
        chunker: TextChunker,
        embeddings: FastEmbedEmbeddingService,
        vector_store: MongoDBVectorStore,
    ) -> None:
        self.parser = parser
        self.chunker = chunker
        self.embeddings = embeddings
        self.vector_store = vector_store

    async def ingest_document(self, filename: str, content: bytes) -> UploadResponse:
        logger.info("rag.ingest.start", extra={"document_name": filename})
        text = self.parser.extract_text(filename, content)
        chunks = self.chunker.chunk(text)
        if not chunks:
            raise ValueError("No text chunks could be extracted from the uploaded document")

        vectors = await self.embeddings.embed_texts(chunks)
        result = self.vector_store.insert_document_with_chunks(filename, chunks, vectors)
        logger.info("rag.ingest.done", extra={"document_id": result.document_id, "chunks": result.chunks_indexed})
        return UploadResponse(
            document_id=result.document_id,
            filename=result.filename,
            chunks_indexed=result.chunks_indexed,
        )

    def delete_document(self, document_id: str) -> DeleteDocumentResponse:
        logger.info("rag.delete.start", extra={"document_id": document_id})
        result = self.vector_store.delete_document(document_id)
        logger.info(
            "rag.delete.done",
            extra={
                "document_id": result.document_id,
                "deleted": result.deleted,
                "chunks_deleted": result.chunks_deleted,
            },
        )
        return DeleteDocumentResponse(
            document_id=result.document_id,
            deleted=result.deleted,
            chunks_deleted=result.chunks_deleted,
        )

    async def retrieve(
        self,
        query: str,
        top_k: int,
        document_ids: list[str] | None = None,
    ) -> list[SourceChunk]:
        logger.info("rag.retrieve.start", extra={"top_k": top_k, "selected_documents": len(document_ids or [])})
        query_vector = await self.embeddings.embed_query(query)
        sources = self.vector_store.vector_search(query_vector, top_k=top_k, document_ids=document_ids)
        logger.info("rag.retrieve.done", extra={"sources": len(sources)})
        return sources
