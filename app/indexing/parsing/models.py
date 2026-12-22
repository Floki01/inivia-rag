"""Estructuras de datos de la transcripción.

`TranscripcionLLM` es el ESQUEMA DE SALIDA del modelo (structured outputs):
lo único que le pedimos es el contenido. El capítulo y el número de página
los asignamos nosotros en código: son datos que ya conocemos y no queremos
que el modelo los adivine.
"""

from dataclasses import dataclass

from pydantic import BaseModel, Field


class TranscripcionLLM(BaseModel):
    """Lo único que le pedimos al modelo: la página en Markdown.

    Un solo `str` (no una lista de bloques): el modelo no decide cómo partir la
    página; eso lo hace el chunking, cortando por los títulos `#` y `##`.
    """

    contenido: str = Field(
        min_length=1,
        description="La página completa en Markdown, corregida y limpia, en orden de lectura.",
    )


@dataclass(frozen=True)
class TranscribedPage:
    """Una página lista para guardar en `content.page`."""

    chapter_number: int  # asignado en chapters.py
    page_number: int  # 1-indexado, como en el libro
    markdown: str  # TranscripcionLLM.contenido, tal cual
    # Linaje: con qué se generó (la transcripción no es determinista).
    model: str
    prompt_version: str
