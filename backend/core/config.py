from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "REVA Voice AI"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    mongodb_uri: str | None = None
    mongodb_db: str = "reva_kb"
    mongodb_documents_collection: str = "documents"
    mongodb_chunks_collection: str = "chunks"
    mongodb_vector_index: str = "vector_index"

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dimensions: int = 384
    embedding_cache_dir: str = "data/fastembed_cache"

    groq_api_key: str | None = None
    groq_model: str = "llama-3.1-8b-instant"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: int = 60
    groq_max_tokens: int = 220

    deepgram_api_key: str | None = None
    deepgram_model: str = "nova-3"
    deepgram_language: str = "en"

    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    elevenlabs_model: str = "eleven_flash_v2_5"
    elevenlabs_output_format: str = "mp3_44100_128"

    livekit_url: str = "ws://livekit:7880"
    livekit_browser_url: str | None = None
    livekit_api_key: str | None = "devkey"
    livekit_api_secret: str | None = "secret"

    chunk_size: int = 900
    chunk_overlap: int = 120
    rag_top_k: int = 3
    rag_num_candidates: int = 40
    audio_output_dir: str = "data/audio"
    prompt_store_path: str = "data/system_prompt.txt"
    selected_documents_path: str = "data/selected_documents.json"

    default_system_prompt: str = (
        "You are REVA, a real-time voice agent. Answer using uploaded knowledge-base "
        "context first. Keep voice replies under 4 short sentences. If context is "
        "insufficient, say what is missing."
    )


settings = Settings()
