"""Etapa de CHUNKING de la indexación: content.page → content.chunk.

    chunker.py     → lógica pura (sin base de datos): fácil de probar y ajustar
    repository.py  → SQL: leer páginas, reemplazar chunks
    __main__.py    → línea de comandos (revisar primero, --save para guardar)

Los chunks son datos DERIVADOS: se pueden borrar y regenerar sin volver a
transcribir. Prototipado en app/indexing/01_chunking_y_embeddings.ipynb.
"""
