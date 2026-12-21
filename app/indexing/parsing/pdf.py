"""Acceso al PDF con PyMuPDF. Único módulo de parsing que importa `pymupdf`.

Si mañana cambias de librería (pdfplumber, pypdfium2...), solo cambia este archivo.
"""

import pymupdf


def render_page_png(page: pymupdf.Page, dpi: int) -> bytes:
    """Renderiza una página del PDF como imagen PNG.

    Más DPI = el modelo lee mejor el texto pequeño, pero la imagen pesa más
    y consume más tokens de entrada.
    """
    # TODO: page.get_pixmap(dpi=dpi).tobytes("png")
    raise NotImplementedError


def extract_native_text(page: pymupdf.Page) -> str:
    """Texto embebido en el PDF. Exacto en ortografía, pero sin estructura visual."""
    # TODO: page.get_text()
    raise NotImplementedError


def extract_chapter(native_text: str) -> str:
    """Obtiene el capítulo desde el encabezado repetido de la página.

    Cada página empieza con "libro para la conducción en chile" seguido del
    capítulo (p. ej. "la persona en el tránsito"). Se guarda como metadato de
    la página; la ruta fina de cada bloque la da el modelo en `Block.seccion`.
    """
    # TODO: tomar la segunda línea no vacía del texto nativo.
    raise NotImplementedError
