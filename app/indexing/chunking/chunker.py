"""Lógica de chunking (sin base de datos): páginas de un capítulo → chunks.

Estrategia:
  1. Se unen las páginas de cada capítulo en un solo texto. Así una sección que
     empieza en una página y termina en la siguiente queda en el mismo chunk,
     y un chunk nunca mezcla dos capítulos.
  2. Se corta con RecursiveCharacterTextSplitter, prefiriendo títulos, luego
     recuadros/diagramas/tablas, luego párrafos, líneas, oraciones y palabras.
     Solo baja de nivel si el trozo sigue siendo más largo que CHUNK_SIZE.
  3. Los trozos de menos de MIN_CHUNK caracteres (título suelto, frase de
     introducción) se fusionan con el siguiente.
  4. Cada chunk guarda su rango de páginas y la ruta de títulos donde cae.
"""

import bisect
import re
import statistics
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

# Separadores en orden de prioridad. Las etiquetas [RECUADRO], [DIAGRAMA] y
# [TABLA] vienen del prompt de transcripción: cortar ANTES de ellas evita
# partir un recuadro por la mitad.
SEPARATORS = [
    "\n# ", "\n### ", "\n##### ",
    "\n[RECUADRO]", "\n[DIAGRAMA]", "\n[TABLA]",
    "\n\n", "\n", ". ", " ",
]
CHUNK_SIZE = 2000  # caracteres; la mediana de las secciones ### es ~1.450
CHUNK_OVERLAP = 0  # sin solapamiento: evita preguntas duplicadas
MIN_CHUNK = 400  # los chunks más cortos se fusionan con el siguiente

_splitter = RecursiveCharacterTextSplitter(
    separators=SEPARATORS,
    keep_separator="start",  # el título queda al inicio del chunk siguiente
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    add_start_index=True,  # posición del chunk dentro del texto del capítulo
)

_HEADING = re.compile(r"^(#{1,5}) +(.+?)\s*$", re.MULTILINE)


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
    heading: str  # "Capítulo N: título > sección > subsección"
    content: str


def heading_path(headings: list[tuple[int, int, str]], position: int, chapter: str) -> str:
    """Ruta de títulos vigente en `position` del texto.

    `headings` son (posición, nivel, texto) ordenados por posición. Un título
    nuevo cierra los de menor jerarquía (un ### cierra el ##### anterior).
    """
    path: dict[int, str] = {}
    for pos, level, text in headings:
        if pos > position:
            break
        path[level] = text
        for deeper in [n for n in path if n > level]:
            del path[deeper]
    parts = [chapter] + [path[n] for n in sorted(path) if n > 1]  # el '#' lo cubre el capítulo
    return " > ".join(parts)


def merge_short(chunks: list[Chunk]) -> list[Chunk]:
    """Un chunk de menos de MIN_CHUNK caracteres se pega al inicio del siguiente
    del mismo capítulo; si es el último, al final del anterior."""
    result: list[Chunk] = []
    pending: Chunk | None = None  # chunk corto esperando al siguiente

    for c in chunks:
        if pending:
            c = Chunk(pending.page_start, c.page_end, c.heading, pending.content + "\n\n" + c.content)
            pending = None
        if len(c.content) < MIN_CHUNK:
            pending = c
        else:
            result.append(c)

    if pending:  # el último del capítulo era corto
        if result:
            last = result.pop()
            pending = Chunk(
                last.page_start, pending.page_end, last.heading, last.content + "\n\n" + pending.content
            )
        result.append(pending)
    return result


def chunk_chapter(pages: list[PageText]) -> list[Chunk]:
    """Chunks de UN capítulo. `pages` debe venir ordenado por número de página."""
    text, starts, numbers = "", [], []
    for p in pages:
        starts.append(len(text))
        numbers.append(p.page_number)
        # "\n" y no "\n\n": si una oración sigue en la página siguiente, no se inventa un párrafo
        text += p.markdown.strip() + "\n"

    def page_at(position: int) -> int:
        """Página a la que pertenece una posición del texto concatenado."""
        return numbers[bisect.bisect_right(starts, position) - 1]

    headings = [(m.start(), len(m.group(1)), m.group(2)) for m in _HEADING.finditer(text)]
    chapter = f"Capítulo {pages[0].chapter_number}: {pages[0].chapter_title}"

    chunks = [
        Chunk(
            page_start=page_at(doc.metadata["start_index"]),
            page_end=page_at(doc.metadata["start_index"] + len(doc.page_content) - 1),
            heading=heading_path(headings, doc.metadata["start_index"], chapter),
            content=doc.page_content.strip(),
        )
        for doc in _splitter.create_documents([text])
    ]
    return merge_short(chunks)


def chunk_pages(pages: list[PageText]) -> list[Chunk]:
    """Chunks de todas las páginas, capítulo por capítulo."""
    chunks: list[Chunk] = []
    by_chapter: dict[int, list[PageText]] = {}
    for p in sorted(pages, key=lambda p: p.page_number):
        by_chapter.setdefault(p.chapter_number, []).append(p)
    for chapter_pages in by_chapter.values():
        chunks.extend(chunk_chapter(chapter_pages))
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
