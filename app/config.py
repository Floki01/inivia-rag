from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Debe coincidir con el modelo de embedding: text-embedding-3-small → 1536.
    # Cambiar de modelo obliga a recrear la columna y re-embeber todo.
    embedding_dimensions: int = 1536

    # Base de datos (Postgres + pgvector). Las tablas viven en el esquema
    # `content` (app/core/schema.py). Por defecto apunta al Postgres de
    # docker-compose.yml (puerto 5433 en tu PC).
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/inivia_rag"

    # Indexing — transcripción (PDF → Markdown por página)
    # Acepta OPENAI_VISION_MODEL o MODELO_VISION (el nombre que usaba el notebook).
    openai_vision_model: str = Field(
        default="gpt-4o-mini",
        validation_alias=AliasChoices("OPENAI_VISION_MODEL", "MODELO_VISION"),
    )
    docs_dir: Path = Path("data/docs")
    render_dpi: int = 170

    # Observabilidad: trazas de OpenAI en Phoenix (app/core/tracing.py).
    # Apagado por defecto; requiere `uv run phoenix serve` en otra terminal.
    phoenix_tracing: bool = False
    phoenix_url: str = "http://localhost:6006"

    # Querying: chunks de contexto por pregunta. 3 porque el eval de retrieval
    # dio hit@3 = 1.0 (app/evals/retrieval.py).
    top_k: int = 3

    # Generación: similitud coseno a partir de la cual una pregunta nueva se
    # considera repetida de una guardada (app/generation/dedup.py).
    # Calibrado a mano con 287 preguntas (caps. 1-3): entre 0,85 y 0,90, 8 de 9
    # pares eran la misma pregunta (p. ej. recordar y comprender con la misma
    # respuesta); entre 0,80 y 0,85, la mitad eran preguntas distintas.
    # Falso positivo conocido: datos distintos con la misma redacción
    # ("aumenta un 1.300%" vs "un 300%"): los embeddings distinguen mal las cifras.
    dedup_threshold: float = 0.85


settings = Settings()
