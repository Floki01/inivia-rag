"""Detección de preguntas repetidas por similitud de embeddings (pgvector, coseno).

Se embebe "enunciado + respuesta correcta": dos preguntas con la misma respuesta
y un enunciado parecido evalúan lo mismo, aunque sus distractores sean distintos.
"""

from dataclasses import dataclass

from sqlalchemy import Connection, select

from app.core.schema import question
from app.generation.generator import Pregunta


@dataclass(frozen=True)
class Vecina:
    """Una pregunta ya guardada, parecida a la nueva."""

    question_id: int
    chunk_id: int
    bloom: str
    enunciado: str
    score: float  # similitud coseno: 1 = idéntica, 0 = sin relación


def texto_para_embedding(p: Pregunta) -> str:
    return f"{p.enunciado}\n{p.respuesta}"


def vecinas(conn: Connection, vector: list[float], k: int = 3) -> list[Vecina]:
    """Las k preguntas guardadas más parecidas, de la más a la menos parecida (TOP-K del diagrama)."""
    distance = question.c.embedding.cosine_distance(vector).label("distance")
    rows = conn.execute(
        select(question.c.id, question.c.chunk_id, question.c.bloom_level, question.c.statement, distance)
        .where(question.c.embedding.is_not(None))
        .order_by(distance)
        .limit(k)
    )
    return [Vecina(r.id, r.chunk_id, r.bloom_level, r.statement, 1 - r.distance) for r in rows]


def es_duplicada(nueva: Pregunta, vecinas: list[Vecina], umbral: float) -> Vecina | None:
    """El rombo del diagrama: devuelve la vecina que la hace repetida, o None si es nueva.

    Regla simple: basta con la más parecida (vecinas viene ordenada de mayor a menor
    score). Se compara contra TODOS los niveles: una pregunta de "aplicar" casi idéntica
    a una de "recordar" también cuenta como repetida.
    """
    if vecinas and vecinas[0].score >= umbral:
        return vecinas[0]
    return None
