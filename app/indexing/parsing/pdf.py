"""Acceso al PDF con PyMuPDF. Único módulo de parsing que importa `pymupdf`.

Si mañana cambias de librería (pdfplumber, pypdfium2...), solo cambia este archivo.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class PageInput:
    """Lo que el modelo multimodal necesita de una página."""

    page_number: int  # 1-indexado, como en el libro
    image_png: bytes
    native_text: str


def render_page_png(page: pymupdf.Page, dpi: int) -> bytes:
    """Renderiza una página como PNG.

    Más DPI = el modelo lee mejor el texto pequeño, pero la imagen pesa más
    y consume más tokens de entrada.
    """
    return page.get_pixmap(dpi=dpi).tobytes("png")


def extract_native_text(page: pymupdf.Page) -> str:
    """Texto embebido en el PDF. Exacto en ortografía, pero sin estructura visual."""
    return page.get_text()


def page_count(pdf_path: Path) -> int:
    with pymupdf.open(pdf_path) as doc:
        return doc.page_count


def iter_pages(pdf_path: Path, page_numbers: Iterable[int], dpi: int) -> Iterator[PageInput]:
    """Recorre las páginas pedidas (1-indexadas) y entrega imagen + texto nativo.

    Es un generador: renderiza una página a la vez, así no se cargan todas
    las imágenes en memoria.
    """
    with pymupdf.open(pdf_path) as doc:
        for number in page_numbers:
            page = doc[number - 1]  # PyMuPDF cuenta desde 0; el libro desde 1
            yield PageInput(
                page_number=number,
                image_png=render_page_png(page, dpi),
                native_text=extract_native_text(page),
            )
