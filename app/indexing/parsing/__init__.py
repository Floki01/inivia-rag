"""Etapa de PARSING de la indexación: PDF → Markdown + highlights, por página.

Flujo (ver diagrama de Indexación):

    pdf ──► imagen + texto ──► modelo multimodal ──► JSON (caché) ──► pages / page_highlights

Reglas de extracción (detalle en prompts.py):
  - Texto principal en Markdown, con la jerarquía de títulos según el estilo
    visual (## grande subrayado, ### azul pequeño). El capítulo (#) lo asignas
    tú en app/indexing/chapters.py.
  - Recuadros, destacados y datos de figuras van aparte, como "highlights".
  - Figuras: solo se transcriben si sus números están ESCRITOS. Si hay que
    estimarlos, se ignoran: preferimos perder información antes que inventarla.

Enfoque híbrido: el modelo recibe la IMAGEN (estructura) y el TEXTO NATIVO
de PyMuPDF (ortografía y cifras exactas) en la misma llamada.

Módulos (una dependencia externa por módulo):

    models.py      → esquema de salida del modelo (PageExtraction) y ParsedPage
    pdf.py         → PyMuPDF: imagen y texto nativo de cada página
    prompts.py     → instrucciones del modelo (task description, examples, task)
    vision.py      → OpenAI: mensajes y llamada con structured outputs
    storage.py     → caché JSON en data/processed/
    repository.py  → SQLAlchemy: guarda en las tablas pages y page_highlights
    pipeline.py    → orquesta los anteriores, página por página y en orden
    __main__.py    → línea de comandos (--chapter, --pages, --force, --no-db)

Uso:
    uv run python -m app.indexing.parsing --chapter 2
"""

from app.indexing.parsing.models import ParsedPage
from app.indexing.parsing.pipeline import parse_pages

__all__ = ["ParsedPage", "parse_pages"]
