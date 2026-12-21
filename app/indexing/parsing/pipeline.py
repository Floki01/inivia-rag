"""Orquestador del parsing: une pdf.py → prompts.py → vision.py → storage.py.

No contiene lógica propia de PDF ni de OpenAI: decide el orden, qué páginas
procesar y qué contexto pasar entre páginas.

Las páginas se procesan EN ORDEN (no en paralelo) a propósito: cada página
recibe la última sección de la anterior, para que el modelo sepa dónde
continúa un texto que empieza sin título.
"""

import logging
import re
from collections.abc import Iterable
from pathlib import Path

from openai import AsyncOpenAI

from app.config import settings
from app.indexing.chapters import Chapter
from app.indexing.parsing import pdf, storage, vision
from app.indexing.parsing.models import ParsedPage
from app.indexing.parsing.prompts import PROMPT_VERSION, build_task

log = logging.getLogger(__name__)

_HEADING = re.compile(r"^(#{2,4})\s+(.+?)\s*$", re.MULTILINE)


def last_section(markdown: str, previous: list[str]) -> list[str]:
    """Ruta de títulos vigente al final de una página.

    Recorre los ##, ### y #### en orden, manteniendo una pila por nivel:
    un ## reemplaza toda la ruta; un ### reemplaza lo que había desde el
    nivel 3; etc. Si la página no tiene títulos, la ruta no cambia.
    """
    path = list(previous)
    for hashes, title in _HEADING.findall(markdown):
        level = len(hashes) - 2  # ## → 0, ### → 1, #### → 2
        path = path[:level] + [title]
    return path


async def parse_pages(
    pdf_path: Path,
    pages: Iterable[int],
    chapter_of: dict[int, Chapter],
    out_dir: Path,
    client: AsyncOpenAI,
    *,
    force: bool = False,
) -> list[ParsedPage]:
    """Procesa las páginas pedidas y devuelve todas (nuevas + ya en caché).

    Idempotente: una página con JSON existente no se envía al modelo, salvo
    con `force=True`. Para reprocesar una sola página, borra su JSON.
    """
    results: list[ParsedPage] = []
    section_path: list[str] = []

    # 1) ¿Qué páginas faltan? (las que no tienen JSON, o todas con --force)
    page_list = sorted(pages)
    pending = [
        n for n in page_list if force or not storage.page_output_path(out_dir, n).exists()
    ]

    # 2) Recorrer en orden. Las páginas en caché solo aportan contexto (sección).
    pending_set = set(pending)
    inputs = pdf.iter_pages(pdf_path, pending, settings.render_dpi)
    for number in page_list:
        path = storage.page_output_path(out_dir, number)

        if number not in pending_set:
            parsed = storage.read_parsed_page(path)
            log.info("pág. %3d  en caché", number)
        else:
            page = next(inputs)
            chapter = chapter_of[number]
            task = build_task(
                page.native_text,
                page_number=number,
                chapter_title=chapter.title,
                previous_section=" > ".join(section_path) or None,
            )
            result = await vision.extract_page(client, page.image_png, task)
            parsed = ParsedPage(
                book=settings.book_title,
                source_file=pdf_path.name,
                page_number=number,
                chapter_number=chapter.number,
                chapter_title=chapter.title,
                is_empty=result.extraction.is_empty,
                markdown=result.extraction.markdown,
                highlights=result.extraction.highlights,
                model=result.model,
                prompt_version=PROMPT_VERSION,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
            )
            storage.write_parsed_page(path, parsed)
            log.info(
                "pág. %3d  procesada  (%d highlights, %d+%d tokens)%s",
                number,
                len(parsed.highlights),
                parsed.input_tokens,
                parsed.output_tokens,
                "  [vacía]" if parsed.is_empty else "",
            )

        section_path = last_section(parsed.markdown, section_path)
        results.append(parsed)

    return results
