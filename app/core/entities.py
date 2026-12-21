"""Entidades de dominio del RAG: cómo se representa un chunk DENTRO de la app.

No dependen de SQLAlchemy, pgvector ni OpenAI. Son el "idioma común" entre
las etapas:

    chunking   → crea   Chunk (sin embedding)
    embeddings → completa Chunk.embedding
    repository → convierte Chunk ⇄ ChunkRecord (tabla en db_models.py)
    retriever  → devuelve RetrievedChunk (Chunk + score de similitud)

Separar entidad (aquí) de tabla (db_models.py) permite cambiar la base
de datos sin tocar indexing/ ni querying/.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChunkMetadata:
    """De dónde viene un chunk. Sirve para citar la fuente y filtrar búsquedas.

    `frozen=True`: los metadatos no cambian una vez creados.
    """

    source: str  # nombre del PDF
    page_number: int  # 1-indexado, como en el libro
    chapter: str  # encabezado de la página
    section: str  # ruta de títulos: "Capítulo > Subsección"
    block_types: tuple[str, ...]  # tipos de bloque que forman el chunk
    chunk_index: int  # posición del chunk dentro de su página

    @property
    def citation(self) -> str:
        """Texto para citar la evidencia, p. ej. 'pág. 55 · Tablas resumen'."""
        return f"pág. {self.page_number} · {self.section}"


@dataclass
class Chunk:
    """Un fragmento de contenido listo para indexar o ya recuperado.

    `embedding` es None mientras el chunk sale del chunking y se completa
    en la etapa de embeddings, antes de guardarlo.
    """

    content: str
    metadata: ChunkMetadata
    token_count: int
    embedding: list[float] | None = None

    @property
    def is_embedded(self) -> bool:
        return self.embedding is not None


@dataclass(frozen=True)
class RetrievedChunk:
    """Resultado del vector search: el chunk y qué tan parecido es a la pregunta.

    `score` = similitud coseno (1 = idéntico, 0 = no relacionado).
    pgvector devuelve DISTANCIA coseno (<=>); el repository la convierte:
    score = 1 - distancia.
    """

    chunk: Chunk
    score: float
