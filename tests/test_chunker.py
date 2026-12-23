"""Tests de la lógica pura del chunker (sin base de datos ni OpenAI).

    uv run pytest
"""

from app.indexing.chunking.chunker import (
    CHUNK_SIZE,
    MIN_CHUNK,
    Chunk,
    PageText,
    chapter_text,
    chunk_chapter,
    merge_short,
    pages_in_piece,
)


def page(n: int, markdown: str, chapter: int = 2) -> PageText:
    return PageText(chapter, "Los principios de la conducción", n, markdown)


def test_chapter_text_une_palabra_cortada_entre_paginas():
    text = chapter_text([page(20, "para avisar que temporal-"), page(21, "mente se está obstruyendo")])
    assert "temporalmente<!-- page:21 --> se está obstruyendo" in text


def test_pages_in_piece_marca_al_final_no_cuenta():
    # La marca de la pág. 12 está al final, sin texto después: el trozo es solo de la 11.
    used, current = pages_in_piece("texto de la 11\n<!-- page:12 -->\n", current_page=11)
    assert used == [11]
    assert current == 12  # pero el trozo siguiente ya empieza en la 12


def test_pages_in_piece_cruza_paginas():
    used, _ = pages_in_piece("fin de la 18\n<!-- page:19 -->\ninicio de la 19", current_page=18)
    assert (min(used), max(used)) == (18, 19)


def test_merge_short_titulo_suelto_va_al_siguiente():
    chunks = [
        Chunk(23, 23, "Cap > La energía y las leyes físicas", "## La energía y las leyes físicas"),
        Chunk(23, 23, "Cap > La energía del movimiento", "## La energía del movimiento\n\n" + "x" * MIN_CHUNK),
    ]
    [merged] = merge_short(chunks)
    assert merged.content.startswith("## La energía y las leyes físicas")
    assert merged.heading == "Cap > La energía del movimiento"


def test_merge_short_cola_va_al_anterior():
    chunks = [
        Chunk(21, 22, "Cap > Los espejos", "## Los espejos\n\n" + "x" * MIN_CHUNK),
        Chunk(22, 22, "Cap > Los espejos", "final corto de los espejos"),
        Chunk(23, 23, "Cap > Otra sección", "## Otra sección\n\n" + "y" * MIN_CHUNK),
    ]
    result = merge_short(chunks)
    assert len(result) == 2
    assert result[0].content.endswith("final corto de los espejos")
    assert result[0].page_end == 22


def test_chunk_chapter_corta_antes_del_recuadro_y_no_lo_parte():
    intro = "Párrafo de introducción. " * 60  # ~1.500 caracteres
    box = "**COSTOS DE LOS SINIESTROS DE TRÁNSITO**\n\n" + "\n".join(f"- Costo número {i}." for i in range(40))
    chunks = chunk_chapter([page(7, f"## Costos\n\n{intro}\n\n{box}")])
    with_box = [c for c in chunks if "COSTOS DE LOS SINIESTROS" in c.content]
    assert len(with_box) == 1
    assert with_box[0].content.startswith("**COSTOS DE LOS SINIESTROS DE TRÁNSITO**")
    assert "Costo número 39." in with_box[0].content  # el recuadro completo, no la mitad


def test_chunk_chapter_seccion_que_cruza_pagina():
    chunks = chunk_chapter([
        page(18, "## Los neumáticos\n\nLos neumáticos son el único punto de apoyo. " * 5),
        page(19, "Además, es importante revisar la presión. " * 5),
    ])
    assert all(len(c.content) <= CHUNK_SIZE for c in chunks)
    assert chunks[0].heading == "Capítulo 2: Los principios de la conducción > Los neumáticos"
    assert (chunks[0].page_start, chunks[-1].page_end) == (18, 19)
    assert not any("<!--" in c.content for c in chunks)
