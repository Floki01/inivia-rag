"""Preguntarle al RAG desde la terminal.

    uv run python -m app.querying "¿Cada cuántos años hay que cambiar los neumáticos?"
    uv run python -m app.querying "..." --k 5 --context     # ver los chunks que recibió el modelo
"""

import argparse
import asyncio

from app.config import settings
from app.core.database import engine
from app.core.openai_client import get_openai_client
from app.core.tracing import setup_tracing
from app.querying.pipeline import answer_question
from app.querying.prompt import format_pages


async def run(question: str, k: int, show_context: bool) -> None:
    with engine.connect() as conn:
        answer = await answer_question(get_openai_client(), conn, question, k)

    if show_context:
        print("── Contexto ──")
        for i, h in enumerate(answer.hits, start=1):
            print(f"{i}. [{format_pages(h)}] {h.heading}  (score {h.score:.3f})")
        print()
    print(answer.text)
    print(f"\n(páginas citadas: {answer.cited_pages or '—'} · {answer.model})")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.querying")
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=settings.top_k, help="chunks de contexto")
    parser.add_argument("--context", action="store_true", help="mostrar los chunks recuperados")
    args = parser.parse_args()

    provider = setup_tracing(project_name="rag-querying")
    try:
        asyncio.run(run(args.question, args.k, args.context))
    finally:
        if provider:
            provider.force_flush()


if __name__ == "__main__":
    main()
