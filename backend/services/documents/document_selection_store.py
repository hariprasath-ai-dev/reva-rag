import json
from pathlib import Path

from backend.core.config import settings


class DocumentSelectionStore:
    def __init__(self) -> None:
        self._path = Path(settings.selected_documents_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._write([])

    def get(self) -> list[str]:
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        document_ids = payload.get("document_ids", []) if isinstance(payload, dict) else []
        return [str(document_id) for document_id in document_ids if document_id]

    def update(self, document_ids: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(document_id.strip() for document_id in document_ids if document_id.strip()))
        self._write(cleaned)
        return cleaned

    def remove(self, document_id: str) -> list[str]:
        return self.update([selected_id for selected_id in self.get() if selected_id != document_id])

    def _write(self, document_ids: list[str]) -> None:
        self._path.write_text(
            json.dumps({"document_ids": document_ids}, indent=2),
            encoding="utf-8",
        )
