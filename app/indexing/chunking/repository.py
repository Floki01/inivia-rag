"""Lectura de `content.page` y escritura de `content.chunk`."""

from sqlalchemy import Connection, delete, select
from sqlalchemy.exc import IntegrityError

from app.core.schema import chapter, chunk, page
from app.indexing.chunking.chunker import Chunk, PageText


def read_pages(conn: Connection) -> list[PageText]:
    rows = conn.execute(
        select(chapter.c.number, chapter.c.title, page.c.page_number, page.c.markdown)
        .join(chapter, chapter.c.id == page.c.chapter_id)
        .order_by(page.c.page_number)
    )
    return [PageText(*row) for row in rows]


def replace_chunks(
    conn: Connection, chunks: list[Chunk], embeddings: list[list[float]], embedding_model: str
) -> int:
    """Reemplaza TODOS los chunks por estos (con su embedding), en la transacción de `conn`.

    `embeddings[i]` es el vector de `chunks[i]`.

    Falla a propósito si ya hay preguntas apuntando a los chunks actuales
    (FK con ON DELETE RESTRICT): re-chunkear no debe borrar preguntas.
    """
    try:
        conn.execute(delete(chunk))
    except IntegrityError:
        raise RuntimeError(
            "Hay preguntas asociadas a los chunks actuales; no se re-chunkea para no perderlas."
        ) from None
    if len(embeddings) != len(chunks):
        raise ValueError(f"{len(chunks)} chunks pero {len(embeddings)} embeddings")
    conn.execute(
        chunk.insert(),
        [
            {
                "page_start": c.page_start,
                "page_end": c.page_end,
                "heading": c.heading,
                "content": c.content,
                "embedding": vector,
                "embedding_model": embedding_model,
            }
            for c, vector in zip(chunks, embeddings, strict=True)
        ],
    )
    return len(chunks)
