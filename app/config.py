from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Debe coincidir con el modelo de embedding: text-embedding-3-small → 1536.
    # Cambiar de modelo obliga a recrear la columna y re-embeber todo.
    embedding_dimensions: int = 1536

    # Base de datos (Postgres + extensión pgvector)
    # Por defecto apunta al Postgres de docker-compose.yml (puerto 5433 en tu PC).
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/inivia_rag"

    # Indexing — parsing (PDF → Markdown + highlights por página)
    book_title: str = "Libro para la conducción en Chile – Clase B"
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
