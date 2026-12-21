"""Capítulos del libro: los asignas TÚ, no el modelo.

Permite procesar el libro por partes:
    uv run python -m app.indexing.parsing --chapter 2

PROPUESTA INICIAL — REVISAR: los rangos se detectaron automáticamente con el
encabezado repetido de cada página ("libro para la conducción en chile | <capítulo>").
Cada capítulo empieza en su página de portada (la que no tiene encabezado).
La numeración 1..N es correlativa y puede no coincidir con la del índice del libro.

Páginas sin asignar a propósito: 1-4 (portada, créditos, presentación) y
166 (referencias bibliográficas).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    first_page: int  # 1-indexado e inclusivo, como en el libro
    last_page: int  # inclusivo

    @property
    def pages(self) -> range:
        return range(self.first_page, self.last_page + 1)


_CHAPTER_LIST = [
    Chapter(1, "Los siniestros de tránsito", 5, 9),
    Chapter(2, "Los principios de la conducción", 10, 31),
    Chapter(3, "Convivencia vial", 32, 35),
    Chapter(4, "La persona en el tránsito", 36, 66),
    Chapter(5, "Las y los usuarios vulnerables", 67, 75),
    Chapter(6, "Normas de circulación", 76, 107),
    Chapter(7, "Conducción en circunstancias especiales", 108, 125),
    Chapter(8, "Conducción eficiente", 126, 134),
    Chapter(9, "Informaciones importantes", 135, 148),
    Chapter(10, "Señales de tránsito verticales", 149, 160),
    Chapter(11, "Glosario", 161, 165),
    Chapter(12, "Proceso de obtención de licencia de conducir", 167, 169),
]

CHAPTERS: dict[int, Chapter] = {c.number: c for c in _CHAPTER_LIST}


def get_chapter(number: int) -> Chapter:
    try:
        return CHAPTERS[number]
    except KeyError:
        valid = ", ".join(str(n) for n in CHAPTERS)
        raise ValueError(f"Capítulo {number} no existe. Disponibles: {valid}") from None


def chapter_for_page(page_number: int) -> Chapter | None:
    """Capítulo al que pertenece una página, o None si no está asignada."""
    return next((c for c in _CHAPTER_LIST if page_number in c.pages), None)
