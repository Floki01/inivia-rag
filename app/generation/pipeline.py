"""El flujo del diagrama: chunk → generar → embedding → ¿repetida? → guardar o descartar.

Los niveles se generan EN PARALELO y los embeddings van en un solo lote, pero la
revisión es UNA A UNA: cada pregunta guardada pasa a ser "vecina" de la siguiente,
así también se atrapan repetidas dentro de la misma tanda.

Quien llama decide si se queda: `conn.commit()` guarda y `conn.rollback()` deshace
(modo prueba: el flujo es idéntico, pero la base queda como estaba).
"""

import asyncio
import random
from dataclasses import dataclass

from openai import AsyncOpenAI
from sqlalchemy import Connection, select

from app.config import settings
from app.core.schema import chunk
from app.generation import dedup, repository
from app.generation.generator import NIVELES, Bloom, Pregunta, generar
from app.indexing.chunking.embeddings import embed_texts


@dataclass(frozen=True)
class Resultado:
    pregunta: Pregunta
    vecinas: list[dedup.Vecina]       # TOP-K más parecidas al momento de revisarla
    duplicada_de: dedup.Vecina | None  # si no es None, se descartó
    question_id: int | None            # id con que se guardó (None si se descartó)


def leer_chunk(conn: Connection, chunk_id: int):
    row = conn.execute(
        select(chunk.c.id, chunk.c.heading, chunk.c.content).where(chunk.c.id == chunk_id)
    ).one_or_none()
    if row is None:
        raise ValueError(f"No existe el chunk {chunk_id}")
    return row


async def procesar_chunk(
    client: AsyncOpenAI,
    conn: Connection,
    chunk_id: int,
    niveles: tuple[Bloom, ...] = NIVELES,
    n: int = 2,
    umbral: float = settings.dedup_threshold,
    k: int = 3,
    rng: random.Random | None = None,
) -> list[Resultado]:
    ch = leer_chunk(conn, chunk_id)
    por_nivel = await asyncio.gather(
        *(generar(client, ch.id, ch.heading or "", ch.content, nivel, n, rng=rng) for nivel in niveles)
    )
    preguntas = [p for lista in por_nivel for p in lista]
    if not preguntas:
        return []

    vectores = await embed_texts(client, [dedup.texto_para_embedding(p) for p in preguntas])

    resultados = []
    for p, v in zip(preguntas, vectores):  # una a una, a propósito
        cercanas = dedup.vecinas(conn, v, k)
        repetida = dedup.es_duplicada(p, cercanas, umbral)
        qid = None if repetida else repository.guardar(conn, p, v, settings.openai_embedding_model)
        resultados.append(Resultado(p, cercanas, repetida, qid))
    return resultados


def mostrar(resultados: list[Resultado]) -> None:
    for r in resultados:
        p = r.pregunta
        estado = (f"DESCARTADA · repetida de #{r.duplicada_de.question_id} ({r.duplicada_de.score:.3f})"
                  if r.duplicada_de else f"GUARDADA #{r.question_id}")
        print(f"[{p.bloom}] {estado}\n  {p.enunciado}")
        for i, alt in enumerate(p.alternativas):
            print(f"    {'✓' if i == p.correcta else ' '} {'abcd'[i]}) {alt}")
        for vc in r.vecinas:
            print(f"    ~ {vc.score:.3f} #{vc.question_id} [{vc.bloom}] {vc.enunciado[:80]}")
        print()
