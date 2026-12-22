"""Chunking de las páginas transcritas → `content.chunk`.

Por defecto NO guarda: muestra el resumen y algunos chunks para revisarlos.
Cuando te convenza, guarda con --save (reemplaza todos los chunks).

    uv run python -m app.indexing.chunking              # revisar
    uv run python -m app.indexing.chunking --show 5     # ver 5 chunks de ejemplo
    uv run python -m app.indexing.chunking --save       # guardar
"""

import argparse
import random

from app.core.database import engine
from app.indexing.chunking import repository
from app.indexing.chunking.chunker import chunk_pages, summary


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.indexing.chunking")
    parser.add_argument("--save", action="store_true", help="reemplaza los chunks en la base")
    parser.add_argument("--show", type=int, default=3, help="chunks de ejemplo a mostrar")
    args = parser.parse_args()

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
        with engine.begin() as conn:  # una transacción: si algo falla, la tabla queda como estaba
            saved = repository.replace_chunks(conn, chunks)
        print(f"Guardados {saved} chunks en content.chunk.")
    else:
        print("No se guardó nada. Usa --save para reemplazar los chunks en la base.")


if __name__ == "__main__":
    main()
