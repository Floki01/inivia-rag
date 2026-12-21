"""Etapa de PARSING de la indexación: PDF → bloques de texto, una página a la vez.

Flujo (ver diagrama de Indexación):

    pdf ──► dividir en imágenes ──► modelo multimodal ──► JSON de bloques (en disco)

Criterio: se extrae SOLO texto que se entiende por sí mismo (párrafos,
recuadros, tablas, definiciones). Las ilustraciones no se describen.

Por qué un modelo multimodal y no solo `get_text()`:
  - orden de lectura: respetar columnas y separar recuadros del texto corrido;
  - distinguir texto del cuerpo de texto que es parte de un dibujo;
  - tablas cuyos valores son dibujos (puntos en la pág. 55).

Enfoque híbrido: el modelo recibe la IMAGEN (estructura) y el TEXTO NATIVO
de PyMuPDF (ortografía y cifras exactas) en la misma llamada.

Módulos (cada uno con una sola responsabilidad):

    models.py    → esquema de salida del modelo (Block, PageExtraction) y ParsedPage
    pdf.py       → todo lo que toca PyMuPDF: imagen, texto nativo, capítulo
    prompts.py   → instrucciones para el modelo multimodal
    vision.py    → todo lo que toca el modelo: mensajes y llamada a la API
    storage.py   → leer/escribir un JSON por página en data/processed/
    pipeline.py  → orquesta los anteriores para un PDF completo
    __main__.py  → punto de entrada de línea de comandos

Uso:
    uv run python -m app.indexing.parsing
"""

from app.indexing.parsing.models import ParsedPage
from app.indexing.parsing.pipeline import parse_pdf

__all__ = ["ParsedPage", "parse_pdf"]
