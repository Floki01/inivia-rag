"""Orquestador de la transcripción: pdf.py → vision.py → repository.py.

Cada página se GUARDA APENAS SE TRANSCRIBE (una transacción por página): si
el proceso se corta en la página 60, las 59 anteriores ya pagadas quedan en
la base. Re-ejecutar el mismo rango es seguro: las páginas guardadas se omiten
sin llamar al modelo.
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import openai
from openai import AsyncOpenAI
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.config import settings
from app.core.database import engine
from app.indexing.chapters import chapter_for_page
from app.indexing.parsing import pdf, postprocess, repository, vision
from app.indexing.parsing.models import TranscribedPage
from app.indexing.parsing.prompts import PROMPT_VERSION

log = logging.getLogger(__name__)


@dataclass
class TranscriptionReport:
    saved: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)  # ya estaban en la base
    failed: dict[int, str] = field(default_factory=dict)  # página → error


async def transcribe_pages(
    pdf_path: Path, page_numbers: Iterable[int], client: AsyncOpenAI
) -> TranscriptionReport:
    report = TranscriptionReport()

    with engine.begin() as conn:
        chapter_ids = repository.sync_chapters(conn)
        already_saved = repository.saved_page_numbers(conn)

    with pdf.open_pdf(pdf_path) as doc:
        for number in sorted(page_numbers):
            if number in already_saved:
                report.skipped.append(number)
                log.info("pág. %3d  ya está en la base, se omite", number)
                continue

            chapter = chapter_for_page(number)
            if chapter is None:
                report.failed[number] = "no pertenece a ningún capítulo de chapters.py"
                continue

            try:
                image = pdf.render_page_png(doc, number, settings.render_dpi)
                draft = pdf.page_draft_markdown(doc, number)
                chapter_start = number == chapter.first_page
                result = await vision.transcribe_page(client, image, number, draft, chapter_start)
                transcribed = TranscribedPage(
                    chapter_number=chapter.number,
                    page_number=number,
                    markdown=postprocess.fix_heading_levels(result.markdown, chapter_start),
                    model=result.model,
                    prompt_version=PROMPT_VERSION,
                )
                with engine.begin() as conn:  # commit inmediato de ESTA página
                    repository.save_page(conn, chapter_ids[chapter.number], transcribed)
            except openai.AuthenticationError:
                raise  # API key inválida: no tiene sentido seguir con las demás
            except OperationalError:
                raise  # la base no responde: no seguir pagando transcripciones
            except (openai.APIError, ValidationError, ValueError) as e:
                # rate limit, timeout, salida que no cumple el esquema...
                report.failed[number] = f"{type(e).__name__}: {e}"
            except Exception as e:  # p. ej. error de PyMuPDF al renderizar
                report.failed[number] = f"{type(e).__name__}: {e}"
            else:
                report.saved.append(number)
                log.info("pág. %3d  OK (guardada)", number)

            if number in report.failed:
                log.warning("pág. %3d  ERROR -> %s", number, report.failed[number])

    return report
