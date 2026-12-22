"""Etapa de TRANSCRIPCIÓN (parsing) de la indexación: PDF → Markdown por página.

Flujo (ver diagrama de Indexación):

    pdf ─┬─► imagen PNG ─────────────────┬─► modelo multimodal ──► content.page (markdown + linaje)
         └─► borrador Markdown (pymupdf4llm) ┘   (corrige el borrador mirando la imagen)

La transcripción es cara y no determinista: se hace una vez y se persiste,
para poder re-chunkear sin re-transcribir.

Módulos (una dependencia externa por módulo):

    models.py      → esquema de salida del modelo (TranscripcionLLM) y TranscribedPage
    pdf.py         → PyMuPDF: renderizar una página como PNG y extraer su borrador Markdown
    prompts.py     → instrucciones del modelo + PROMPT_VERSION (hash del prompt)
    vision.py      → OpenAI (Responses API) con structured outputs
    postprocess.py → correcciones deterministas del Markdown (niveles de título)
    repository.py  → SQL: content.chapter y content.page
    pipeline.py    → orquesta los anteriores; guarda cada página al instante
    __main__.py    → línea de comandos (--chapter, --pages, --list-chapters)

Prototipado en app/indexing/01_chunking_y_embeddings.ipynb.
"""

from app.indexing.parsing.pipeline import transcribe_pages

__all__ = ["transcribe_pages"]
