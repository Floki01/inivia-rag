"""Lógica de chunking (sin base de datos): páginas de un capítulo → chunks.

Estrategia (prototipada en lab/chunck.ipynb):
  1. Se unen las páginas de cada capítulo en un solo texto, con una marca
     `<!-- page:N -->` al inicio de cada página. Así una sección que cruza de
     página queda en el mismo chunk, y un chunk nunca mezcla dos capítulos.
     Las palabras cortadas con guion entre páginas se reparan al unir.
  2. 1ª pasada, MarkdownHeaderTextSplitter: corta de título a título ("#", "##")
     y guarda el capítulo y la sección en la metadata.
  3. 2ª pasada, RecursiveCharacterTextSplitter: solo parte las secciones de más
     de CHUNK_SIZE, prefiriendo cortar ANTES del título de un recuadro, luego
     entre párrafos, líneas, oraciones y palabras.
  4. Las marcas de página dicen qué páginas cubre cada chunk y luego se quitan.
  5. Los chunks de menos de MIN_CHUNK caracteres se unen con un vecino.

Limitación (ver README): la transcripción no etiqueta los recuadros; se
reconocen por su título en **NEGRITA MAYÚSCULA**, una heurística.
"""

import re
import statistics
from dataclasses import dataclass
from itertools import groupby

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

CHUNK_SIZE = 2000  # caracteres máximos por chunk (salvo uniones de trozos cortos)
MIN_CHUNK = 200  # más corto que esto (p. ej. un título solo) se une a un vecino

PAGE_MARK = re.compile(r"<!-- page:(\d+) -->")

# Línea que es SOLO un título en negrita y mayúsculas: "**RECUERDA:**", "**COSTOS DE ...**".
# Así escribe la transcripción el título de un recuadro. Es un lookahead: corta
# ANTES del título sin consumirlo. Sin flags inline: LangChain envuelve el patrón.
BOX_TITLE = r"\n(?=\*\*[A-ZÁÉÍÓÚÑÜ0-9 ,;:¿?¡!()\-]+\*\*[ \t]*(?:\n|$))"

_by_headings = MarkdownHeaderTextSplitter(
    [("#", "chapter"), ("##", "section")],
    strip_headers=False,  # el título queda dentro del chunk: ayuda al embedding
)
# OJO: MarkdownHeaderTextSplitter convierte cada línea en blanco ("\n\n") en
# "  \n" (dos espacios + salto). Ese es el límite de párrafo real en su salida.
_by_size = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=0,  # sin solapamiento: evita preguntas duplicadas
    is_separator_regex=True,
    keep_separator="start",  # el título de un recuadro queda al inicio de su chunk
    separators=[BOX_TITLE, r"  \n", r"\n", r"\. ", " "],
)


@dataclass(frozen=True)
class PageText:
    """Una página transcrita, tal como sale de content.page."""

    chapter_number: int
    chapter_title: str
    page_number: int
    markdown: str


@dataclass(frozen=True)
class Chunk:
    page_start: int
    page_end: int
    heading: str  # "Capítulo N: título > sección"
    content: str


def chapter_text(pages: list[PageText]) -> str:
    """Une las páginas de un capítulo, con una marca al inicio de cada página.

    Una palabra cortada al final de una página se une con su continuación:
    "temporal-\\n<!-- page:21 -->\\nmente el" → "temporalmente<!-- page:21 --> el".
    """
    text = "\n".join(f"<!-- page:{p.page_number} -->\n{p.markdown.strip()}" for p in pages)
    return re.sub(r"(\w)-\n(<!-- page:\d+ -->)\n(\w+)", r"\1\3\2", text)


def pages_in_piece(content: str, current_page: int) -> tuple[list[int], int]:
    """Páginas donde el trozo tiene texto, y la página vigente al terminar el trozo.

    `PAGE_MARK.split` alterna [texto, número, texto, número, ...]. Una marca al
    FINAL del trozo, sin texto después, no cuenta: esa página empieza en el
    trozo siguiente.
    """
    used = []
    for i, part in enumerate(PAGE_MARK.split(content)):
        if i % 2 == 1:  # número de una marca
            current_page = int(part)
        elif part.strip():  # texto no vacío
            used.append(current_page)
    return used, current_page


def merge_short(chunks: list[Chunk]) -> list[Chunk]:
    """Une los chunks de menos de MIN_CHUNK caracteres con un vecino.

    - Título suelto (empieza con "#"): va al INICIO del siguiente, que es su contenido.
    - Cola de una sección (no empieza con "#"): va al FINAL del anterior, que es su sección.
    """

    def join(a: Chunk, b: Chunk, heading: str) -> Chunk:
        return Chunk(a.page_start, b.page_end, heading, a.content + "\n\n" + b.content)

    result: list[Chunk] = []
    pending_title: Chunk | None = None
    for c in chunks:
        if pending_title:
            c, pending_title = join(pending_title, c, c.heading), None
        if len(c.content) >= MIN_CHUNK:
            result.append(c)
        elif c.content.startswith("#"):
            pending_title = c
        elif result:
            previous = result.pop()
            result.append(join(previous, c, previous.heading))
        else:
            result.append(c)
    if pending_title:
        result.append(pending_title)
    return result


def chunk_chapter(pages: list[PageText]) -> list[Chunk]:
    """Chunks de UN capítulo. `pages` debe venir ordenado por número de página."""
    chapter = f"Capítulo {pages[0].chapter_number}: {pages[0].chapter_title}"
    sections = _by_headings.split_text(chapter_text(pages))
    pieces = _by_size.split_documents(sections)

    chunks: list[Chunk] = []
    current_page = pages[0].page_number
    for piece in pieces:  # en orden: la página vigente pasa de un trozo al siguiente
        used, current_page = pages_in_piece(piece.page_content, current_page)
        content = PAGE_MARK.sub("", piece.page_content).replace("  \n", "\n\n").strip()
        if not content:  # el trozo era solo una marca de página
            continue
        section = (piece.metadata.get("section") or "").replace("**", "")
        chunks.append(
            Chunk(
                page_start=min(used),
                page_end=max(used),
                heading=f"{chapter} > {section}" if section else chapter,
                content=re.sub(r"\n{3,}", "\n\n", content),
            )
        )
    return merge_short(chunks)


def chunk_pages(pages: list[PageText]) -> list[Chunk]:
    """Chunks de todas las páginas, capítulo por capítulo."""
    ordered = sorted(pages, key=lambda p: (p.chapter_number, p.page_number))
    chunks: list[Chunk] = []
    for _, chapter_pages in groupby(ordered, key=lambda p: p.chapter_number):
        chunks.extend(chunk_chapter(list(chapter_pages)))
    return chunks


def summary(chunks: list[Chunk]) -> str:
    """Estadísticas de largo para decidir si guardar o ajustar parámetros."""
    if len(chunks) < 2:
        return f"{len(chunks)} chunks"
    lengths = [len(c.content) for c in chunks]
    p25, median, p75 = statistics.quantiles(lengths, n=4)
    multipage = sum(c.page_end > c.page_start for c in chunks)
    return (
        f"{len(chunks)} chunks | mediana {median:.0f} | p25 {p25:.0f} | p75 {p75:.0f} "
        f"| min {min(lengths)} | max {max(lengths)}\n"
        f"{multipage} chunks abarcan más de una página; "
        f"{sum(n < MIN_CHUNK for n in lengths)} miden menos de {MIN_CHUNK} caracteres"
    )
