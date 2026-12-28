"""Consultas del quiz: preguntas al azar (sin revelar la correcta) y corrección de respuestas."""

from dataclasses import dataclass

from sqlalchemy import Connection, func, select

from app.core.schema import chapter, chunk, page, question, question_option

# Lo que el quiz muestra: todo menos las rechazadas (hoy todas son 'pending': no hay juez aún).
VISIBLE = question.c.status != "rejected"


@dataclass(frozen=True)
class Alternativa:
    id: int
    texto: str


@dataclass(frozen=True)
class PreguntaQuiz:
    id: int
    enunciado: str
    nivel: str
    capitulo: int
    alternativas: list[Alternativa]  # en su orden; SIN marcar la correcta


@dataclass(frozen=True)
class Correccion:
    correcta: bool
    alternativa_correcta_id: int
    explicacion: str | None
    paginas: tuple[int, int]
    seccion: str | None  # ruta de títulos del chunk de donde salió


@dataclass(frozen=True)
class Capitulo:
    numero: int
    titulo: str
    preguntas: int


def _con_capitulo():
    """question → chunk → página de inicio → capítulo."""
    return (question.join(chunk, chunk.c.id == question.c.chunk_id)
            .join(page, page.c.page_number == chunk.c.page_start)
            .join(chapter, chapter.c.id == page.c.chapter_id))


def capitulos(conn: Connection) -> list[Capitulo]:
    rows = conn.execute(
        select(chapter.c.number, chapter.c.title, func.count(question.c.id))
        .select_from(_con_capitulo()).where(VISIBLE)
        .group_by(chapter.c.number, chapter.c.title).order_by(chapter.c.number)
    )
    return [Capitulo(*r) for r in rows]


def preguntas_al_azar(
    conn: Connection, n: int, nivel: str | None = None, capitulo: int | None = None
) -> list[PreguntaQuiz]:
    query = (select(question.c.id, question.c.statement, question.c.bloom_level, chapter.c.number)
             .select_from(_con_capitulo()).where(VISIBLE)
             .order_by(func.random()).limit(n))
    if nivel:
        query = query.where(question.c.bloom_level == nivel)
    if capitulo:
        query = query.where(chapter.c.number == capitulo)
    preguntas = conn.execute(query).all()
    if not preguntas:
        return []

    alternativas: dict[int, list[Alternativa]] = {}
    for o in conn.execute(
        select(question_option.c.id, question_option.c.question_id, question_option.c.text)
        .where(question_option.c.question_id.in_([p.id for p in preguntas]))
        .order_by(question_option.c.question_id, question_option.c.position)
    ):
        alternativas.setdefault(o.question_id, []).append(Alternativa(o.id, o.text))

    return [PreguntaQuiz(p.id, p.statement, p.bloom_level, p.number, alternativas.get(p.id, []))
            for p in preguntas]


def corregir(conn: Connection, question_id: int, alternativa_id: int) -> Correccion | None:
    """None si la pregunta no existe o la alternativa no es de esa pregunta."""
    fila = conn.execute(
        select(question.c.explanation, chunk.c.page_start, chunk.c.page_end, chunk.c.heading,
               question_option.c.id.label("correcta_id"))
        .select_from(question.join(chunk, chunk.c.id == question.c.chunk_id)
                     .join(question_option, (question_option.c.question_id == question.c.id)
                           & question_option.c.is_correct))
        .where(question.c.id == question_id, VISIBLE)
    ).one_or_none()
    if fila is None:
        return None
    es_de_la_pregunta = conn.execute(
        select(question_option.c.id).where(question_option.c.id == alternativa_id,
                                           question_option.c.question_id == question_id)
    ).first()
    if es_de_la_pregunta is None:
        return None
    return Correccion(alternativa_id == fila.correcta_id, fila.correcta_id, fila.explanation,
                      (fila.page_start, fila.page_end), fila.heading)
