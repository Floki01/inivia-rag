"""Acceso al PDF con PyMuPDF. Único módulo de parsing que importa `pymupdf`.

Si mañana cambias de librería (pdfplumber, pypdfium2...), solo cambia este archivo.
"""

from pathlib import Path

import pymupdf
import pymupdf4llm


def open_pdf(pdf_path: Path) -> pymupdf.Document:
    """Abre el PDF. Úsalo con `with` para que se cierre al terminar."""
    return pymupdf.open(pdf_path)


def render_page_png(doc: pymupdf.Document, page_number: int, dpi: int) -> bytes:
    """Renderiza una página (1-indexada, como en el libro) como PNG.

    Más DPI = el modelo lee mejor el texto pequeño, pero la imagen pesa más.
    """
    page = doc[page_number - 1]  # PyMuPDF cuenta desde 0; el libro desde 1
    return page.get_pixmap(dpi=dpi).tobytes("png")


def page_draft_markdown(doc: pymupdf.Document, page_number: int) -> str:
    """Borrador en Markdown de una página (1-indexada), sacado de la capa de texto del PDF.

    Las palabras son exactas (no hay OCR), pero la estructura no es confiable:
    títulos falsos, párrafos unidos, diagramas revueltos. Por eso es solo el
    BORRADOR que el modelo corrige mirando la imagen (ver prompts.py).
    Marca el texto de ilustraciones con <!-- Start/End of picture text -->.
    """
    return pymupdf4llm.to_markdown(
        doc, pages=[page_number - 1], ignore_images=True, show_progress=False
    )
