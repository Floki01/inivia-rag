"""Evaluación de la RECUPERACIÓN: ¿la búsqueda trae el chunk correcto?

Golden set: data/eval/retrieval_golden.json → pregunta + páginas donde está la
respuesta. Se ancla a PÁGINAS, no a chunks: los chunks cambian cada vez que se
ajusta el chunking, las páginas no. Un chunk "acierta" si su rango
page_start..page_end incluye alguna página esperada.

Métricas (código, sin LLM, gratis y repetibles):
    hit@k → ¿hay un chunk correcto entre los k primeros?
    MRR   → 1 / posición del primer chunk correcto (1.0 si es el primero, 0 si no aparece)

En Phoenix: el golden set se sube como DATASET y cada corrida es un EXPERIMENT
(Datasets & Experiments), para comparar configuraciones de chunking.

    uv run python -m app.evals.retrieval            # corre y sube a Phoenix
    uv run python -m app.evals.retrieval --local    # solo en la terminal
"""

import argparse
import asyncio
import hashlib
import json
import statistics
from pathlib import Path

from app.config import settings
from app.core.database import engine
from app.core.openai_client import get_openai_client
from app.indexing.chunking.chunker import CHUNK_SIZE, MIN_CHUNK
from app.indexing.chunking.embeddings import embed_texts
from app.querying.vector_search import search_by_vector

GOLDEN_PATH = Path("data/eval/retrieval_golden.json")
K = 5


# ── Métricas puras ──────────────────────────────────────────────────────────
def first_relevant_rank(hits: list[dict], pages: list[int]) -> int | None:
    """Posición (1, 2, ...) del primer chunk que cubre alguna página esperada."""
    for rank, h in enumerate(hits, start=1):
        if any(h["page_start"] <= p <= h["page_end"] for p in pages):
            return rank
    return None


def hit_at(k: int, hits: list[dict], pages: list[int]) -> float:
    rank = first_relevant_rank(hits, pages)
    return 1.0 if rank is not None and rank <= k else 0.0


def reciprocal_rank(hits: list[dict], pages: list[int]) -> float:
    rank = first_relevant_rank(hits, pages)
    return 1.0 / rank if rank else 0.0


# ── Evaluadores para Phoenix (reciben `output` = resultado del task, `expected` = salida esperada)
def expected_pages(expected) -> list[int]:
    """Si el dataset se subió como CSV desde la UI, `pages` llega como texto "[16, 17]"."""
    pages = expected["pages"]
    return json.loads(pages) if isinstance(pages, str) else pages


def hit_at_1(output, expected) -> float:
    return hit_at(1, output, expected_pages(expected))


def hit_at_3(output, expected) -> float:
    return hit_at(3, output, expected_pages(expected))


def hit_at_5(output, expected) -> float:
    return hit_at(5, output, expected_pages(expected))


def mrr(output, expected) -> float:
    return reciprocal_rank(output, expected_pages(expected))


# ── Ejecución ───────────────────────────────────────────────────────────────
def load_golden() -> tuple[list[dict], str]:
    raw = GOLDEN_PATH.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:8]


def make_task(vectors: dict[str, list[float]], k: int):
    """Task del experimento: pregunta → top-k chunks (como dicts serializables)."""

    def task(input) -> list[dict]:
        with engine.connect() as conn:
            hits = search_by_vector(conn, vectors[input["question"]], k)
        return [
            {"page_start": h.page_start, "page_end": h.page_end, "heading": h.heading, "score": round(h.score, 3)}
            for h in hits
        ]

    return task


def print_report(golden: list[dict], outputs: list[list[dict]]) -> None:
    pages = [g["pages"] for g in golden]
    for name, fn in [("hit@1", lambda o, p: hit_at(1, o, p)), ("hit@3", lambda o, p: hit_at(3, o, p)),
                     ("hit@5", lambda o, p: hit_at(5, o, p)), ("MRR  ", reciprocal_rank)]:
        print(f"{name}  {statistics.mean(fn(o, p) for o, p in zip(outputs, pages)):.3f}")
    misses = [(g, o) for g, o in zip(golden, outputs) if first_relevant_rank(o, g["pages"]) != 1]
    print(f"\nPreguntas donde el chunk correcto NO quedó 1º ({len(misses)} de {len(golden)}):")
    for g, o in misses:
        rank = first_relevant_rank(o, g["pages"])
        print(f"  [{rank or '✗'}] {g['question']}  (esperada pág. {g['pages']}, 1º: págs. "
              f"{o[0]['page_start']}-{o[0]['page_end']} {o[0]['heading'].split(' > ')[-1]})")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.evals.retrieval")
    parser.add_argument("--k", type=int, default=K, help="chunks a recuperar por pregunta")
    parser.add_argument("--local", action="store_true", help="no subir a Phoenix")
    parser.add_argument("--dataset", help="nombre de un dataset YA creado en Phoenix (p. ej. desde la UI)")
    parser.add_argument("--name", help="nombre del experimento (por defecto chunk<size>-k<k>)")
    args = parser.parse_args()

    golden, golden_hash = load_golden()
    dataset = None
    if args.dataset:
        # El examen lo manda Phoenix: se usan las preguntas tal como están en la UI.
        from phoenix.client import Client

        try:
            dataset = Client(base_url=settings.phoenix_url).datasets.get_dataset(dataset=args.dataset)
        except Exception:
            raise SystemExit(f"No existe el dataset '{args.dataset}' en Phoenix: revisa el nombre en Datasets.")
        golden = [{"question": e["input"]["question"], "pages": expected_pages(e["output"])} for e in dataset.examples]

    questions = [g["question"] for g in golden]
    # Una sola llamada para embeber TODAS las preguntas: el task solo busca en la base.
    vectors = dict(zip(questions, asyncio.run(embed_texts(get_openai_client(), questions)), strict=True))
    task = make_task(vectors, args.k)

    print_report(golden, [task({"question": q}) for q in questions])

    if not args.local:
        from phoenix.client import Client
        from phoenix.client.experiments import run_experiment

        client = Client(base_url=settings.phoenix_url)
        name = args.dataset or f"retrieval-golden-{golden_hash}"  # si cambia el golden set, es otro dataset
        if dataset is None:
            try:
                dataset = client.datasets.get_dataset(dataset=name)
            except Exception:
                dataset = client.datasets.create_dataset(
                    name=name,
                    inputs=[{"question": g["question"]} for g in golden],
                    outputs=[{"pages": g["pages"]} for g in golden],
                    dataset_description="Preguntas de los capítulos 1-3 con las páginas donde está la respuesta.",
                )
        run_experiment(
            dataset=dataset,
            task=task,
            evaluators=[hit_at_1, hit_at_3, hit_at_5, mrr],
            experiment_name=args.name or f"chunk{CHUNK_SIZE}-k{args.k}",
            experiment_metadata={
                "chunk_size": CHUNK_SIZE,
                "min_chunk": MIN_CHUNK,
                "k": args.k,
                "embedding_model": settings.openai_embedding_model,
            },
            print_summary=False,
        )
        print(f"\nExperimento subido a Phoenix → {settings.phoenix_url} (Datasets & Experiments → {name})")


if __name__ == "__main__":
    main()
