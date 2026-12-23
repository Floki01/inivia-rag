"""Chunking + embeddings de las páginas transcritas → `content.chunk`.

Por defecto NO guarda ni llama a OpenAI: muestra el resumen y algunos chunks
para revisarlos. Cuando te convenza, --save calcula los embeddings y
reemplaza todos los chunks en la base.

    uv run python -m app.indexing.chunking              # revisar
    uv run python -m app.indexing.chunking --show 5     # ver 5 chunks de ejemplo
    uv run python -m app.indexing.chunking --save       # embeddings + guardar

Con PHOENIX_TRACING=true en el .env, las llamadas de embeddings quedan en
Phoenix (proyecto "pipeline-chunking") con sus tokens y costo.
"""

import argparse
import asyncio
import random

from app.config import settings
from app.core.database import engine, init_db
from app.core.openai_client import get_openai_client
from app.core.tracing import setup_tracing
from app.indexing.chunking import repository
from app.indexing.chunking.chunker import Chunk, chunk_pages, summary
from app.indexing.chunking.embeddings import embed_chunks


async def save(chunks: list[Chunk]) -> int:
    tracer = setup_tracing(project_name="pipeline-chunking")
    try:
        # Embeddings ANTES de abrir la transacción: si OpenAI falla, la base no se toca.
        vectors = await embed_chunks(get_openai_client(), chunks)
    finally:
        if tracer:
            tracer.force_flush()
    with engine.begin() as conn:  # una transacción: si algo falla, la tabla queda como estaba
        return repository.replace_chunks(conn, chunks, vectors, settings.openai_embedding_model)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.indexing.chunking")
    parser.add_argument("--save", action="store_true", help="calcula embeddings y reemplaza los chunks")
    parser.add_argument("--show", type=int, default=3, help="chunks de ejemplo a mostrar")
    args = parser.parse_args()

    init_db()
    with engine.connect() as conn:
        pages = repository.read_pages(conn)
    if not pages:
        raise SystemExit("content.page está vacía: transcribe primero (python -m app.indexing.parsing).")

    chunks = chunk_pages(pages)
    print(f"{len(pages)} páginas → {summary(chunks)}\n")

    for c in random.sample(chunks, min(args.show, len(chunks))):
        print(f"── págs. {c.page_start}-{c.page_end} · {c.heading} · {len(c.content)} caracteres")
        print(c.content[:500] + ("…" if len(c.content) > 500 else ""), end="\n\n")

    if args.save:
        saved = asyncio.run(save(chunks))
        print(f"Guardados {saved} chunks con embedding ({settings.openai_embedding_model}) en content.chunk.")
    else:
        print("No se guardó nada. Usa --save para calcular embeddings y reemplazar los chunks.")


if __name__ == "__main__":
    main()
