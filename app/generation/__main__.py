"""Generar preguntas desde la terminal.

Por defecto es una PRUEBA: hace todo el flujo (incluido el descarte de repetidas)
pero al final deshace los cambios. Con --save las preguntas quedan en la base.

    uv run python -m app.generation 73                 # probar con el chunk 73
    uv run python -m app.generation 73 74 --save       # generar y guardar
    uv run python -m app.generation --all --save       # todos los chunks
    uv run python -m app.generation 73 --niveles aplicar --n 3 --umbral 0.85

Con PHOENIX_TRACING=true las llamadas quedan en Phoenix (proyecto "pipeline-generation").
"""

import argparse
import asyncio

from sqlalchemy import select

from app.config import settings
from app.core.database import engine, init_db
from app.core.openai_client import get_openai_client
from app.core.schema import chunk
from app.core.tracing import setup_tracing
from app.generation.generator import NIVELES
from app.generation.pipeline import mostrar, procesar_chunk


async def run(chunk_ids: list[int], niveles, n: int, umbral: float, save: bool) -> None:
    client = get_openai_client()
    guardadas = descartadas = 0
    with engine.connect() as conn:
        for chunk_id in chunk_ids:
            print(f"══ chunk {chunk_id} ══")
            resultados = await procesar_chunk(client, conn, chunk_id, niveles, n, umbral)
            mostrar(resultados)
            guardadas += sum(r.question_id is not None for r in resultados)
            descartadas += sum(r.duplicada_de is not None for r in resultados)
            if save:
                conn.commit()  # un commit por chunk: si se corta a la mitad, lo anterior queda
        if not save:
            conn.rollback()
    modo = "guardadas" if save else "se guardarían (prueba: no se guardó nada)"
    print(f"{guardadas} {modo} · {descartadas} descartadas por repetidas")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.generation")
    parser.add_argument("chunk_ids", nargs="*", type=int, help="ids de chunk")
    parser.add_argument("--all", action="store_true", help="todos los chunks")
    parser.add_argument("--niveles", nargs="+", choices=NIVELES, default=list(NIVELES))
    parser.add_argument("--n", type=int, default=2, help="máximo de preguntas por nivel y chunk")
    parser.add_argument("--umbral", type=float, default=settings.dedup_threshold)
    parser.add_argument("--save", action="store_true", help="guardar (si no, es solo prueba)")
    args = parser.parse_args()

    init_db()
    chunk_ids = args.chunk_ids
    if args.all:
        with engine.connect() as conn:
            chunk_ids = list(conn.execute(select(chunk.c.id).order_by(chunk.c.id)).scalars())
    if not chunk_ids:
        parser.error("indica ids de chunk o --all")

    provider = setup_tracing(project_name="pipeline-generation")
    try:
        asyncio.run(run(chunk_ids, tuple(args.niveles), args.n, args.umbral, args.save))
    finally:
        if provider:
            provider.force_flush()


if __name__ == "__main__":
    main()
