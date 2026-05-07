from pathlib import Path

from backend.core.config import settings


class PromptStore:
    def __init__(self) -> None:
        self._path = Path(settings.prompt_store_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text(settings.default_system_prompt, encoding="utf-8")

    def get(self) -> str:
        prompt = self._path.read_text(encoding="utf-8").strip()
        return prompt or settings.default_system_prompt

    def update(self, prompt: str) -> None:
        clean_prompt = prompt.strip()
        if clean_prompt:
            self._path.write_text(clean_prompt, encoding="utf-8")
