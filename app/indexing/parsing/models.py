"""Estructuras de datos de la etapa de parsing.

`Block` y `PageExtraction` son además el ESQUEMA de salida del modelo
multimodal: se pasan como `response_format` (structured outputs) y la API
garantiza que la respuesta cumple este esquema. No hace falta parsear texto.
"""

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field


class BlockType(StrEnum):
    """Tipos de bloque que el modelo puede extraer de una página."""

    TITULO = "titulo"  # títulos y subtítulos de sección
    PARRAFO = "parrafo"  # texto corrido, literal
    RECUADRO = "recuadro"  # cajas de color o destacadas (una por columna)
    TABLA = "tabla"  # tablas en Markdown; puntos/marcas → ✓
    DEFINICION = "definicion"  # "término: explicación" de etiquetas de figura
    PIE_FIGURA = "pie_figura"  # texto que acompaña a una imagen, literal
    GRAFICO_DATOS = "grafico_datos"  # gráficos con cifras reales, en prosa


class Block(BaseModel):
    """Un bloque de contenido de la página, en orden de lectura."""

    tipo: BlockType
    seccion: str = Field(
        description="Ruta de títulos visibles, p. ej. 'Capítulo > Subsección'."
    )
    texto: str = Field(description="Contenido del bloque, transcrito literalmente.")


class PageExtraction(BaseModel):
    """Respuesta del modelo para UNA página. Lista vacía = página sin contenido."""

    bloques: list[Block]


@dataclass
class ParsedPage:
    """Resultado del parsing de una página: bloques + metadatos de origen."""

    source: str  # nombre del PDF de origen
    page_number: int  # 1-indexado, como lo ve el lector del libro
    chapter: str  # capítulo, tomado del encabezado repetido de la página
    blocks: list[Block]

    @property
    def is_empty(self) -> bool:
        """True si la página no tiene bloques (portada, separador, decorativa)."""
        return not self.blocks
