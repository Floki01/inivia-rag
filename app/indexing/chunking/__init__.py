"""Etapa de CHUNKING de la indexación: content.page → content.chunk.

    chunker.py     → lógica pura (sin base de datos): fácil de probar y ajustar
    embeddings.py  → OpenAI: un vector por chunk (heading + contenido)
    repository.py  → SQL: leer páginas, reemplazar chunks con su embedding
    __main__.py    → línea de comandos (revisar primero, --save para embeber y guardar)

Los chunks son datos DERIVADOS: se pueden borrar y regenerar sin volver a
transcribir. Prototipado en lab/chunck.ipynb (tests en tests/test_chunker.py).
"""
