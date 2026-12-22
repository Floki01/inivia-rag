"""Capítulos del libro: los asignas TÚ, no el modelo.

Es la fuente de la tabla `content.chapter` (se carga sola al transcribir) y
permite procesar el libro por partes:
    uv run python -m app.indexing.parsing --chapter 2

Solo los capítulos 1-9 son texto para RAG. Los anexos (desde la pág. 149:
señales, glosario, licencia) quedan fuera en esta versión.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    # 1-indexado e inclusivo, como en el libro. Es la página con el TÍTULO del
    # capítulo (letra de 30 pt). La portada anterior, que solo tiene el número
    # del capítulo, queda fuera: no tiene texto para el RAG.
    first_page: int
    last_page: int  # inclusivo

    @property
    def pages(self) -> range:
        return range(self.first_page, self.last_page + 1)


_CHAPTER_LIST = [
    Chapter(1, "Los siniestros de tránsito", 6, 9),
    Chapter(2, "Los principios de la conducción", 11, 31),
    Chapter(3, "Convivencia vial", 33, 35),
    Chapter(4, "La persona en el tránsito", 37, 66),
    Chapter(5, "Las y los usuarios vulnerables", 68, 75),
    Chapter(6, "Normas de circulación", 77, 107),
    Chapter(7, "Conducción en circunstancias especiales", 109, 125),
    Chapter(8, "Conducción eficiente", 127, 134),
    Chapter(9, "Informaciones importantes", 136, 148),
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
