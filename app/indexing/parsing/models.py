"""Estructuras de datos de la etapa de parsing.

Dos grupos:

1. ESQUEMA DE SALIDA DEL MODELO (Pydantic): `PageExtraction` y `Highlight`.
   Se pasan como `response_format` (structured outputs): la API obliga al
   modelo a responder con este esquema y el SDK lo convierte en objetos.
   En structured outputs todos los campos son obligatorios: un campo opcional
   se declara `str | None` SIN valor por defecto.

2. RESULTADO GUARDADO (`ParsedPage`): lo que devolvió el modelo + metadatos
   de origen y de costo. Se guarda igual en el JSON y en la tabla `pages`.
"""

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────────────────
# 1. Esquema de salida del modelo
# ─────────────────────────────────────────────────────────────────────────────
class HighlightKind(StrEnum):
    """Contenido que NO va en el texto principal, sino como extra revisable."""

    DESTACADO = "destacado"  # frase resaltada con barra lateral o color
    RECUADRO = "recuadro"  # caja con encabezado de color (viñetas, listas)
    TABLA_DATOS = "tabla_datos"  # figura con números ESCRITOS → tabla Markdown
    FIGURA_TEXTO = "figura_texto"  # oración completa escrita dentro de una figura


class Highlight(BaseModel):
    kind: HighlightKind
    title: str | None = Field(description="Título del recuadro o figura; null si no tiene.")
    section: str = Field(
        description="Ruta de títulos donde aparece, p. ej. 'Título ## > Título ###'."
    )
    content: str = Field(description="Contenido en Markdown, transcrito literalmente.")


class PageExtraction(BaseModel):
    """Respuesta del modelo para UNA página."""

    is_empty: bool = Field(description="true si la página no tiene contenido útil.")
    markdown: str = Field(description="Contenido principal en Markdown (sin highlights).")
    highlights: list[Highlight]


# ─────────────────────────────────────────────────────────────────────────────
# 2. Resultado guardado (JSON en disco ⇄ fila en `pages` + `page_highlights`)
# ─────────────────────────────────────────────────────────────────────────────
@dataclass
class ParsedPage:
    # Origen
    book: str  # título legible del libro
    source_file: str  # nombre del PDF (identifica la edición)
    page_number: int  # 1-indexado, como en el libro
    chapter_number: int  # asignado por ti en chapters.py
    chapter_title: str

    # Contenido (lo que devolvió el modelo)
    is_empty: bool
    markdown: str
    highlights: list[Highlight]

    # Trazabilidad: qué produjo este resultado y cuánto costó
    model: str
    prompt_version: str
    input_tokens: int
    output_tokens: int
