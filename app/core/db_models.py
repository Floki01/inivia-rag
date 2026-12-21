"""Esquema de la base vectorial (Postgres + pgvector) con SQLAlchemy 2.0.

Entidad vs. tabla: `ChunkRecord` (aquí) es cómo se GUARDA un chunk;
`Chunk` (app/core/entities.py) es cómo lo USA la app.

VERSIÓN PRELIMINAR: una sola tabla, `chunks`. Cada fila es un fragmento
listo para el vector search: su texto, su embedding y los metadatos que
permiten citar la fuente y filtrar la búsqueda.

    indexing  → INSERT de chunks (contenido + embedding + metadatos)
    querying  → SELECT ... ORDER BY embedding <=> :query_vector LIMIT k

Requiere la extensión en la base: CREATE EXTENSION IF NOT EXISTS vector;
"""

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.config import settings


class Base(DeclarativeBase):
    """Base declarativa: todas las tablas heredan de aquí."""


# ═════════════════════════════════════════════════════════════════════════════
# DATOS FUENTE: resultado del parsing (lo caro, se produce una vez)
#
#   pages ──1:N──► page_highlights
#
# Mismos campos que el JSON de data/processed/ (ParsedPage). Los chunks se
# DERIVAN de estas tablas: se pueden borrar y regenerar con otra estrategia
# sin volver a llamar al modelo multimodal.
# ═════════════════════════════════════════════════════════════════════════════
class PageRecord(Base):
    """Una página del libro ya convertida a Markdown."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # ── Origen ─────────────────────────────────────────────────────────────
    book: Mapped[str] = mapped_column(String(255))
    source_file: Mapped[str] = mapped_column(String(255))  # identifica la edición
    page_number: Mapped[int] = mapped_column(Integer)  # 1-indexado, como en el libro
    chapter_number: Mapped[int] = mapped_column(Integer)  # asignado en chapters.py
    chapter_title: Mapped[str] = mapped_column(String(255))

    # ── Contenido ──────────────────────────────────────────────────────────
    content: Mapped[str] = mapped_column(Text)  # Markdown principal (sin highlights)
    is_empty: Mapped[bool] = mapped_column(Boolean)  # portadas: el chunking las salta

    # ── Trazabilidad: qué la produjo y cuánto costó ────────────────────────
    model: Mapped[str] = mapped_column(String(64))
    prompt_version: Mapped[str] = mapped_column(String(32))
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Al borrar una página se borran sus highlights (reprocesar = reemplazar).
    highlights: Mapped[list["HighlightRecord"]] = relationship(
        back_populates="page",
        cascade="all, delete-orphan",
        order_by="HighlightRecord.position",
    )

    __table_args__ = (
        # Una fila por página y edición: recargar reemplaza, no duplica.
        UniqueConstraint("source_file", "page_number", name="uq_pages_source_page"),
        Index("ix_pages_chapter", "chapter_number"),
    )

    def __repr__(self) -> str:
        return f"<PageRecord p.{self.page_number} cap.{self.chapter_number}>"


class HighlightRecord(Base):
    """Recuadro, destacado o dato de figura: un extra revisable de la página."""

    __tablename__ = "page_highlights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)  # orden de aparición en la página

    kind: Mapped[str] = mapped_column(String(32))  # destacado|recuadro|tabla_datos|figura_texto
    title: Mapped[str | None] = mapped_column(Text)  # nullable: los destacados no tienen
    section: Mapped[str] = mapped_column(Text)  # "Título ## > Título ###"
    content: Mapped[str] = mapped_column(Text)  # Markdown

    page: Mapped[PageRecord] = relationship(back_populates="highlights")

    __table_args__ = (Index("ix_page_highlights_kind", "kind"),)

    def __repr__(self) -> str:
        return f"<HighlightRecord {self.kind} page_id={self.page_id} #{self.position}>"


# ═════════════════════════════════════════════════════════════════════════════
# DATOS DERIVADOS: chunks listos para el vector search
# ═════════════════════════════════════════════════════════════════════════════

class ChunkRecord(Base):
    """Fila de la tabla `chunks`. Es el formato de ALMACENAMIENTO: la app trabaja
    con la entidad `Chunk` de entities.py y el repository convierte entre ambos."""

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # ── Contenido ──────────────────────────────────────────────────────────
    # Texto que se envía al LLM como contexto en el querying.
    content: Mapped[str] = mapped_column(Text)

    # Embedding del `content`. La dimensión la fija el modelo de embedding;
    # pgvector rechaza vectores de otro tamaño.
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dimensions))

    # ── Metadatos de origen (para citar la fuente) ─────────────────────────
    source: Mapped[str] = mapped_column(String(255))  # nombre del PDF
    page_number: Mapped[int] = mapped_column(Integer)  # 1-indexado, como en el libro
    chapter: Mapped[str] = mapped_column(String(255))  # encabezado de la página
    # Ruta de títulos que entrega el modelo, p. ej. "Capítulo > Subsección".
    section: Mapped[str] = mapped_column(Text)

    # ── Metadatos de chunking ──────────────────────────────────────────────
    # Tipos de los bloques que forman el chunk (titulo, parrafo, tabla...).
    # Lista porque un chunk puede agrupar varios bloques de la misma sección.
    block_types: Mapped[list[str]] = mapped_column(ARRAY(String(32)))
    # Posición del chunk dentro de su página: ordena y evita duplicados.
    chunk_index: Mapped[int] = mapped_column(Integer)
    token_count: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        # Índice ANN (HNSW) para el vector search por similitud coseno.
        # `vector_cosine_ops` debe coincidir con el operador de la consulta (<=>).
        Index(
            "ix_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Filtros por metadatos ("solo el capítulo de señales") y re-indexar un PDF.
        Index("ix_chunks_source_page", "source", "page_number"),
    )

    def __repr__(self) -> str:
        return f"<ChunkRecord id={self.id} {self.source} p.{self.page_number} #{self.chunk_index}>"
