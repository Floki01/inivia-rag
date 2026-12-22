"""Transcripción del PDF a Markdown, guardada en `content.page`.

Ejemplos:
    uv run python -m app.indexing.parsing --list-chapters
    uv run python -m app.indexing.parsing --pages 15          # probar una página
    uv run python -m app.indexing.parsing --chapter 2         # un capítulo
    uv run python -m app.indexing.parsing --pages 6-75        # un rango

Re-ejecutar es seguro: las páginas ya guardadas se omiten sin llamar al modelo.
Con PHOENIX_TRACING=true en el .env, cada llamada queda en Phoenix (proyecto
"pipeline-transcripcion") con su tiempo, tokens y costo.
Para re-transcribir una página, bórrala de content.page (y sus chunks).
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from app.config import settings
from app.core.database import init_db
from app.core.openai_client import get_openai_client
from app.core.tracing import setup_tracing
from app.indexing.chapters import CHAPTERS, get_chapter
from app.indexing.parsing.pipeline import transcribe_pages


def parse_page_range(value: str) -> list[int]:
    """'15' → [15]; '15-18' → [15..18]; '15,20-21' → [15, 20, 21]."""
    pages: list[int] = []
    for part in value.split(","):
        start, _, end = part.strip().partition("-")
        pages.extend(range(int(start), int(end or start) + 1))
    return pages


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.indexing.parsing",
        description="Transcribe páginas del PDF a Markdown con un modelo multimodal.",
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--chapter", type=int, help="número de capítulo (ver chapters.py)")
    target.add_argument("--pages", type=parse_page_range, help="p. ej. 15, 6-75 o 15,20-21")
    target.add_argument("--list-chapters", action="store_true", help="muestra los capítulos")
    parser.add_argument("--pdf", type=Path, help="PDF a procesar (por defecto, el único en data/docs)")
    return parser


def resolve_pdf(arg: Path | None) -> Path:
    if arg:
        return arg
    pdfs = sorted(settings.docs_dir.glob("*.pdf"))
    if len(pdfs) != 1:
        sys.exit(f"Hay {len(pdfs)} PDF en {settings.docs_dir}: indica cuál con --pdf.")
    return pdfs[0]


async def run(args: argparse.Namespace) -> None:
    pages = list(get_chapter(args.chapter).pages) if args.chapter else args.pages
    init_db()
    # Proyecto distinto al del lab ("lab-transcripcion"): así el costo del
    # libro real no se mezcla con las pruebas.
    tracer = setup_tracing(project_name="pipeline-transcripcion")
    try:
        report = await transcribe_pages(resolve_pdf(args.pdf), pages, get_openai_client())
    finally:
        if tracer:
            tracer.force_flush()  # envía las últimas trazas antes de salir

    print(
        f"\nGuardadas {len(report.saved)} | ya estaban {len(report.skipped)} "
        f"| fallidas {len(report.failed)}  (de {len(pages)} páginas)"
    )
    if report.failed:
        print(f"Páginas fallidas: {sorted(report.failed)}")


def main() -> None:
    args = build_parser().parse_args()
    if args.list_chapters:
        for c in CHAPTERS.values():
            print(f"{c.number}. {c.title}  (págs. {c.first_page}-{c.last_page})")
        return
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # oculta un log por request
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
