"""Guarda el resultado del parsing en Postgres (tablas `pages` y `page_highlights`).

Único módulo de parsing que usa SQLAlchemy. Convierte `ParsedPage` (dominio)
en `PageRecord` + `HighlightRecord` (almacenamiento).
"""

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.db_models import HighlightRecord, PageRecord
from app.indexing.parsing.models import ParsedPage


def to_record(parsed: ParsedPage) -> PageRecord:
    return PageRecord(
        book=parsed.book,
        source_file=parsed.source_file,
        page_number=parsed.page_number,
        chapter_number=parsed.chapter_number,
        chapter_title=parsed.chapter_title,
        content=parsed.markdown,
        is_empty=parsed.is_empty,
        model=parsed.model,
        prompt_version=parsed.prompt_version,
        input_tokens=parsed.input_tokens,
        output_tokens=parsed.output_tokens,
        highlights=[
            HighlightRecord(
                position=i,
                kind=h.kind.value,
                title=h.title,
                section=h.section,
                content=h.content,
            )
            for i, h in enumerate(parsed.highlights)
        ],
    )


def save_pages(session: Session, pages: list[ParsedPage]) -> int:
    """Reemplaza las páginas dadas en la base (borra la versión anterior e inserta).

    Reemplazar en vez de actualizar campo a campo es más simple y deja la
    base idéntica al JSON. Los highlights se borran en cascada.
    """
    for parsed in pages:
        session.execute(
            delete(PageRecord).where(
                PageRecord.source_file == parsed.source_file,
                PageRecord.page_number == parsed.page_number,
            )
        )
        session.add(to_record(parsed))
    return len(pages)
