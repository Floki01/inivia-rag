"""Punto de entrada del parsing.

Ejemplos:
    uv run python -m app.indexing.parsing --chapter 2          # un capítulo
    uv run python -m app.indexing.parsing --pages 15-16        # probar el prompt
    uv run python -m app.indexing.parsing --pages 38 --force   # reprocesar una página
    uv run python -m app.indexing.parsing --chapter 2 --no-db  # solo JSON, sin Postgres
    uv run python -m app.indexing.parsing --list-chapters

Flujo: PDF → modelo multimodal → JSON en data/processed/ → tablas `pages`
y `page_highlights`. Las páginas con JSON existente no se reenvían al modelo.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from app.config import settings
from app.core.openai_client import get_openai_client
from app.indexing.chapters import CHAPTERS, Chapter, chapter_for_page, get_chapter
from app.indexing.parsing.pdf import page_count
from app.indexing.parsing.pipeline import parse_pages


def parse_page_range(value: str) -> list[int]:
    """'15' → [15]; '15-18' → [15, 16, 17, 18]; '15,20-21' → [15, 20, 21]."""
    pages: list[int] = []
    for part in value.split(","):
        start, _, end = part.strip().partition("-")
        pages.extend(range(int(start), int(end or start) + 1))
    return pages


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.indexing.parsing",
        description="Convierte páginas del PDF a Markdown con un modelo multimodal.",
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--chapter", type=int, help="número de capítulo (ver chapters.py)")
    target.add_argument("--pages", type=parse_page_range, help="p. ej. 15, 15-18 o 15,20-21")
    target.add_argument("--list-chapters", action="store_true", help="muestra los capítulos")
    parser.add_argument("--pdf", type=Path, help="PDF a procesar (por defecto, el único en data/docs)")
    parser.add_argument("--force", action="store_true", help="reprocesa aunque exista el JSON")
    parser.add_argument("--no-db", action="store_true", help="no guarda en Postgres")
    return parser


def resolve_pdf(arg: Path | None) -> Path:
    if arg:
        return arg
    pdfs = sorted(settings.docs_dir.glob("*.pdf"))
    if len(pdfs) != 1:
        sys.exit(f"Hay {len(pdfs)} PDF en {settings.docs_dir}: indica cuál con --pdf.")
    return pdfs[0]


def resolve_pages(args: argparse.Namespace, total: int) -> dict[int, Chapter]:
    """Páginas a procesar → capítulo de cada una."""
    if args.chapter is not None:
        chapter = get_chapter(args.chapter)
        return {n: chapter for n in chapter.pages}

    chapter_of: dict[int, Chapter] = {}
    for n in args.pages:
        if not 1 <= n <= total:
            sys.exit(f"La página {n} no existe (el PDF tiene {total}).")
        chapter = chapter_for_page(n)
        if chapter is None:
            sys.exit(f"La página {n} no pertenece a ningún capítulo de chapters.py.")
        chapter_of[n] = chapter
    return chapter_of


async def run(args: argparse.Namespace) -> None:
    pdf_path = resolve_pdf(args.pdf)
    chapter_of = resolve_pages(args, page_count(pdf_path))
    out_dir = settings.processed_dir / pdf_path.stem

    parsed = await parse_pages(
        pdf_path, chapter_of.keys(), chapter_of, out_dir, get_openai_client(), force=args.force
    )
    tokens_in = sum(p.input_tokens for p in parsed)
    tokens_out = sum(p.output_tokens for p in parsed)
    print(f"{len(parsed)} páginas listas en {out_dir}  ({tokens_in}+{tokens_out} tokens en total)")

    if args.no_db:
        return

    # Import diferido: con --no-db no hace falta tener Postgres ni el driver.
    from app.core.database import SessionLocal, init_db
    from app.indexing.parsing.repository import save_pages

    init_db()
    with SessionLocal.begin() as session:  # commit al salir; rollback si hay error
        saved = save_pages(session, parsed)
    print(f"{saved} páginas guardadas en Postgres (tablas pages y page_highlights).")


def main() -> None:
    args = build_parser().parse_args()
    if args.list_chapters:
        for c in CHAPTERS.values():
            print(f"{c.number:>2}. {c.title}  (págs. {c.first_page}-{c.last_page})")
        return

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
