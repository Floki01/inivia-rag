"""Guardar preguntas en content.question + content.question_option."""

from sqlalchemy import Connection, insert

from app.core.schema import question, question_option
from app.generation.generator import Pregunta


def guardar(conn: Connection, p: Pregunta, vector: list[float], embedding_model: str) -> int:
    """Inserta la pregunta y sus 4 alternativas. Queda en status 'pending'. Devuelve su id."""
    question_id = conn.execute(
        insert(question).values(
            chunk_id=p.chunk_id,
            statement=p.enunciado,
            explanation=p.explicacion,
            bloom_level=p.bloom,
            embedding=vector,
            embedding_model=embedding_model,
            model=p.model,
            prompt_version=p.prompt_version,
        ).returning(question.c.id)
    ).scalar_one()
    conn.execute(insert(question_option), [
        {"question_id": question_id, "text": alt, "is_correct": i == p.correcta, "position": i}
        for i, alt in enumerate(p.alternativas)
    ])
    return question_id
