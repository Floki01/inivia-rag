"""Acceso al PDF con PyMuPDF. Único módulo de parsing que importa `pymupdf`.

Si mañana cambias de librería (pdfplumber, pypdfium2...), solo cambia este archivo.
"""

from pathlib import Path

import pymupdf


def open_pdf(pdf_path: Path) -> pymupdf.Document:
    """Abre el PDF. Úsalo con `with` para que se cierre al terminar."""
    return pymupdf.open(pdf_path)


def render_page_png(doc: pymupdf.Document, page_number: int, dpi: int) -> bytes:
    """Renderiza una página (1-indexada, como en el libro) como PNG.

    Más DPI = el modelo lee mejor el texto pequeño, pero la imagen pesa más.
    """
    page = doc[page_number - 1]  # PyMuPDF cuenta desde 0; el libro desde 1
    return page.get_pixmap(dpi=dpi).tobytes("png")
