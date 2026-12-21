from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Indexing — parsing (PDF → Markdown por página)
    openai_vision_model: str = "gpt-4o-mini"
    processed_dir: Path = Path("data/processed")
    render_dpi: int = 150

    # Indexing — chunking / almacenamiento
    docs_dir: Path = Path("data/docs")
    index_path: Path = Path("data/index.json")
    chunk_size: int = 800
    chunk_overlap: int = 100

    # Querying
    top_k: int = 4


settings = Settings()
