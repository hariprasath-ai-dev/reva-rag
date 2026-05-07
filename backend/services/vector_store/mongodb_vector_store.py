import logging
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from backend.core.config import settings
from backend.models.schemas import DocumentRecord, SourceChunk

logger = logging.getLogger(__name__)


class UploadInsertResult:
    def __init__(self, document_id: str, filename: str, chunks_indexed: int) -> None:
        self.document_id = document_id
        self.filename = filename
        self.chunks_indexed = chunks_indexed


class DeleteDocumentResult:
    def __init__(self, document_id: str, deleted: bool, chunks_deleted: int) -> None:
        self.document_id = document_id
        self.deleted = deleted
        self.chunks_deleted = chunks_deleted


class MongoDBVectorStore:
    def __init__(self) -> None:
        self._client = None

    def insert_document_with_chunks(
        self,
        filename: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> UploadInsertResult:
        if len(chunks) != len(embeddings):
            raise ValueError("Chunk and embedding counts do not match")

        document_id = str(uuid4())
        now = datetime.now(UTC)
        document = {
            "document_id": document_id,
            "filename": filename,
            "chunk_count": len(chunks),
            "status": "indexed",
            "created_at": now,
        }
        chunk_records = [
            {
                "document_id": document_id,
                "filename": filename,
                "chunk_index": index,
                "text": chunk,
                "embedding": embedding,
                "metadata": {"source": filename},
                "created_at": now,
            }
            for index, (chunk, embedding) in enumerate(zip(chunks, embeddings))
        ]

        db = self._db()
        db[settings.mongodb_documents_collection].insert_one(document)
        if chunk_records:
            db[settings.mongodb_chunks_collection].insert_many(chunk_records)

        logger.info("mongodb.document.indexed", extra={"document_id": document_id, "chunks": len(chunks)})
        return UploadInsertResult(document_id=document_id, filename=filename, chunks_indexed=len(chunks))

    def vector_search(
        self,
        query_embedding: list[float],
        top_k: int,
        document_ids: list[str] | None = None,
    ) -> list[SourceChunk]:
        document_ids = document_ids or []
        search_stage: dict[str, Any] = {
            "index": settings.mongodb_vector_index,
            "path": "embedding",
            "queryVector": query_embedding,
            "numCandidates": max(settings.rag_num_candidates, top_k * 10),
            "limit": top_k,
        }
        if document_ids:
            search_stage["filter"] = {"document_id": {"$in": document_ids}}

        pipeline: list[dict[str, Any]] = [
            {
                "$vectorSearch": search_stage
            },
            {
                "$project": {
                    "_id": 0,
                    "document_id": 1,
                    "filename": 1,
                    "chunk_index": 1,
                    "text": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ]
        try:
            records = list(self._chunks().aggregate(pipeline))
        except Exception:
            if not document_ids:
                raise
            logger.warning("mongodb.vector_search.filtered_fallback", exc_info=True)
            records = self._vector_search_with_post_filter(query_embedding, top_k, document_ids)
        return [SourceChunk(**record) for record in records]

    def _vector_search_with_post_filter(
        self,
        query_embedding: list[float],
        top_k: int,
        document_ids: list[str],
    ) -> list[dict[str, Any]]:
        pipeline: list[dict[str, Any]] = [
            {
                "$vectorSearch": {
                    "index": settings.mongodb_vector_index,
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": max(settings.rag_num_candidates * 3, top_k * 40),
                    "limit": max(top_k * 20, 80),
                }
            },
            {"$match": {"document_id": {"$in": document_ids}}},
            {"$limit": top_k},
            {
                "$project": {
                    "_id": 0,
                    "document_id": 1,
                    "filename": 1,
                    "chunk_index": 1,
                    "text": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ]
        return list(self._chunks().aggregate(pipeline))

    def list_documents(self) -> list[DocumentRecord]:
        records = self._documents().find({}, {"_id": 0}).sort("created_at", -1)
        return [DocumentRecord(**record) for record in records]

    def delete_document(self, document_id: str) -> DeleteDocumentResult:
        db = self._db()
        document_delete = db[settings.mongodb_documents_collection].delete_one({"document_id": document_id})
        chunk_delete = db[settings.mongodb_chunks_collection].delete_many({"document_id": document_id})
        deleted = document_delete.deleted_count > 0
        logger.info(
            "mongodb.document.deleted",
            extra={"document_id": document_id, "deleted": deleted, "chunks": chunk_delete.deleted_count},
        )
        return DeleteDocumentResult(
            document_id=document_id,
            deleted=deleted,
            chunks_deleted=chunk_delete.deleted_count,
        )

    def document_count(self) -> int:
        return self._documents().count_documents({})

    def _db(self):
        if not settings.mongodb_uri:
            raise RuntimeError("MONGODB_URI is not configured")
        return self._get_client()[settings.mongodb_db]

    def _documents(self):
        return self._db()[settings.mongodb_documents_collection]

    def _chunks(self):
        return self._db()[settings.mongodb_chunks_collection]

    def _get_client(self):
        if self._client is not None:
            return self._client

        try:
            from pymongo import MongoClient
        except ImportError as exc:
            raise RuntimeError("Install pymongo to use MongoDB Atlas Vector Search.") from exc

        self._client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
        return self._client
