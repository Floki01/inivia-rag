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


def replace_chunks(conn: Connection, chunks: list[Chunk]) -> int:
    """Reemplaza TODOS los chunks por estos, en la transacción de `conn`.

    Falla a propósito si ya hay preguntas apuntando a los chunks actuales
    (FK con ON DELETE RESTRICT): re-chunkear no debe borrar preguntas.
    """
    try:
        conn.execute(delete(chunk))
    except IntegrityError:
        raise RuntimeError(
            "Hay preguntas asociadas a los chunks actuales; no se re-chunkea para no perderlas."
        ) from None
    conn.execute(
        chunk.insert(),
        [
            {"page_start": c.page_start, "page_end": c.page_end, "heading": c.heading, "content": c.content}
            for c in chunks
        ],
    )
    return len(chunks)
