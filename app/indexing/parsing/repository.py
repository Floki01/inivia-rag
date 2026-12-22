"""Lectura y escritura de `content.chapter` y `content.page`.

Único módulo de parsing que habla con la base de datos. Recibe una conexión
abierta: quien llama decide el alcance de la transacción.
"""

from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert

from app.core.schema import chapter, page
from app.indexing.chapters import CHAPTERS
from app.indexing.parsing.models import TranscribedPage


def sync_chapters(conn: Connection) -> dict[int, int]:
    """Carga los capítulos de chapters.py en `content.chapter` (si faltan).

    Devuelve {número de capítulo: id en la tabla}, que `page.chapter_id` necesita.
    `ON CONFLICT DO NOTHING`: re-ejecutar no duplica ni falla.
    """
    rows = [{"number": c.number, "title": c.title} for c in CHAPTERS.values()]
    conn.execute(insert(chapter).values(rows).on_conflict_do_nothing(index_elements=["number"]))
    return dict(conn.execute(select(chapter.c.number, chapter.c.id)).all())


def saved_page_numbers(conn: Connection) -> set[int]:
    """Páginas que ya están transcritas: no se vuelven a enviar al modelo."""
    return set(conn.scalars(select(page.c.page_number)))


def save_page(conn: Connection, chapter_id: int, transcribed: TranscribedPage) -> None:
    conn.execute(
        page.insert().values(
            chapter_id=chapter_id,
            page_number=transcribed.page_number,
            markdown=transcribed.markdown,
            model=transcribed.model,
            prompt_version=transcribed.prompt_version,
        )
    )
