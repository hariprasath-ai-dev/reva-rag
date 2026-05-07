from backend.core.config import settings


class TextChunker:
    def chunk(self, text: str) -> list[str]:
        clean_text = " ".join(text.split())
        chunks: list[str] = []
        start = 0
        step = max(1, settings.chunk_size - settings.chunk_overlap)

        while start < len(clean_text):
            chunk = clean_text[start : start + settings.chunk_size].strip()
            if chunk:
                chunks.append(chunk)
            start += step

        return chunks
