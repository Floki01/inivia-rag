"""Endpoints del quiz.

    GET  /quiz/capitulos                      capítulos con cuántas preguntas tiene cada uno
    GET  /quiz?n=10&nivel=aplicar&capitulo=2  preguntas al azar, SIN la respuesta correcta
    POST /quiz/{id}/respuesta                 {"alternativa_id": 123} → si acertó + explicación

La correcta se revela recién al responder: así el navegador nunca la tiene antes,
y más adelante cada respuesta puede registrarse (tabla de intentos → dificultad real).
"""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.core.database import engine
from app.quiz import repository

router = APIRouter(prefix="/quiz", tags=["quiz"])


class AlternativaOut(BaseModel):
    id: int
    texto: str


class PreguntaOut(BaseModel):
    id: int
    enunciado: str
    nivel: str
    capitulo: int
    alternativas: list[AlternativaOut]


class CapituloOut(BaseModel):
    numero: int
    titulo: str
    preguntas: int


class RespuestaIn(BaseModel):
    alternativa_id: int


class CorreccionOut(BaseModel):
    correcta: bool
    alternativa_correcta_id: int
    explicacion: str | None
    paginas: str
    seccion: str | None


@router.get("/capitulos", response_model=list[CapituloOut])
def capitulos() -> list[CapituloOut]:
    with engine.connect() as conn:
        return [CapituloOut(**c.__dict__) for c in repository.capitulos(conn)]


@router.get("", response_model=list[PreguntaOut])
def preguntas(
    n: int = Query(10, ge=1, le=50),
    nivel: Literal["recordar", "comprender", "aplicar"] | None = None,
    capitulo: int | None = Query(None, ge=1),
) -> list[PreguntaOut]:
    with engine.connect() as conn:
        items = repository.preguntas_al_azar(conn, n, nivel, capitulo)
    return [PreguntaOut(id=p.id, enunciado=p.enunciado, nivel=p.nivel, capitulo=p.capitulo,
                        alternativas=[AlternativaOut(id=a.id, texto=a.texto) for a in p.alternativas])
            for p in items]


@router.post("/{question_id}/respuesta", response_model=CorreccionOut)
def responder(question_id: int, body: RespuestaIn) -> CorreccionOut:
    with engine.connect() as conn:
        c = repository.corregir(conn, question_id, body.alternativa_id)
    if c is None:
        raise HTTPException(404, "Pregunta o alternativa no encontrada")
    inicio, fin = c.paginas
    return CorreccionOut(correcta=c.correcta, alternativa_correcta_id=c.alternativa_correcta_id,
                         explicacion=c.explicacion, seccion=c.seccion,
                         paginas=f"pág. {inicio}" if inicio == fin else f"págs. {inicio}-{fin}")
